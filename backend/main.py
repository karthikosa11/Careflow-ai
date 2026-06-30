"""
main.py
CareFlow AI — FastAPI application entry point.
Exposes all REST API endpoints consumed by the React frontend.
"""

import os
import sys
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from sqlalchemy.orm import Session

# Load environment variables from .env file
load_dotenv()

# Add backend directory to Python path so relative imports work
sys.path.insert(0, os.path.dirname(__file__))

from metrics.tracker import (
    init_db,
    SessionLocal,
    save_request,
    save_document,
    get_metrics,
    get_pending_requests,
    get_recent_activity,
    update_request_status,
    get_all_documents,
    log_redaction,
)
from rag.pinecone_handler import init_vector_store, add_document_to_store
from graph.automation_graph import run_workflow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ── Startup / shutdown ────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB and vector store on startup."""
    logger.info("CareFlow AI starting up...")
    init_db()
    logger.info("Database initialized")
    try:
        init_vector_store()
        logger.info("Vector store initialized")
    except Exception as e:
        logger.warning("Vector store init warning (non-fatal): %s", e)
    yield
    logger.info("CareFlow AI shutting down")


# ── FastAPI app ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="CareFlow AI",
    description="Healthcare Admin Workflow Automation Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow React dev server on port 3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── DB dependency ─────────────────────────────────────────────────────────────

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Request/Response schemas ──────────────────────────────────────────────────

class ProcessRequest(BaseModel):
    text: str
    request_type: Optional[str] = None  # None = auto-classify


class ReviewAction(BaseModel):
    action: str                         # "approve" | "reject" | "edit"
    edited_response: Optional[str] = None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "service": "CareFlow AI"}


@app.post("/api/process")
async def process_request(body: ProcessRequest, db: Session = Depends(get_db)):
    """
    Main workflow endpoint.
    Accepts free-text staff request, runs LangGraph pipeline, returns structured result.
    """
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=400, detail="Request text cannot be empty")

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="ANTHROPIC_API_KEY not configured. Please add it to your .env file."
        )

    try:
        # Run the full LangGraph workflow
        state = await run_workflow(
            input_text=body.text.strip(),
            request_type=body.request_type or None,
        )

        # Persist result to SQLite
        db_request = save_request(
            db=db,
            request_type=state["request_type"],
            input_text=state["input_text"],
            response=state["response"],
            confidence=state["confidence"],
            human_review_required=state["human_review_required"],
            time_saved=state.get("time_saved", 0),
            redacted=state.get("redacted", False),
        )

        # Log any PII redactions
        if state.get("patterns_matched"):
            log_redaction(db, db_request.id, state["patterns_matched"])

        return {
            "id": db_request.id,
            "request_type": state["request_type"],
            "confidence": round(state["confidence"], 3),
            "reasoning": state.get("reasoning", ""),
            "response": state["response"],
            "human_review_required": state["human_review_required"],
            "redacted": state.get("redacted", False),
            "time_saved": state.get("time_saved", 0),
            "metadata": state.get("metadata", {}),
            "status": "PENDING" if state["human_review_required"] else "COMPLETED",
        }

    except Exception as e:
        logger.error("Workflow error: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Workflow error: {str(e)}")


@app.get("/api/metrics")
def get_dashboard_metrics(db: Session = Depends(get_db)):
    """Return aggregated metrics for the dashboard."""
    return get_metrics(db)


@app.get("/api/pending-review")
def get_pending_review(db: Session = Depends(get_db)):
    """Return all requests flagged for human review."""
    requests = get_pending_requests(db)
    return [
        {
            "id": r.id,
            "request_type": r.request_type,
            "input_text": r.input_text[:200] + "..." if len(r.input_text) > 200 else r.input_text,
            "response": r.response,
            "confidence": round(r.confidence, 3),
            "status": r.status,
            "human_review_required": r.human_review_required,
            "time_saved": r.time_saved,
            "redacted": r.redacted,
            "created_at": r.created_at.isoformat(),
        }
        for r in requests
    ]


@app.post("/api/review/{request_id}")
def review_request(
    request_id: int,
    body: ReviewAction,
    db: Session = Depends(get_db),
):
    """Approve, reject, or edit a flagged request."""
    if body.action not in ("approve", "reject", "edit"):
        raise HTTPException(status_code=400, detail="Action must be 'approve', 'reject', or 'edit'")

    updated = update_request_status(
        db=db,
        request_id=request_id,
        action=body.action,
        edited_response=body.edited_response,
    )

    if not updated:
        raise HTTPException(status_code=404, detail=f"Request {request_id} not found")

    return {
        "id": updated.id,
        "status": updated.status,
        "response": updated.response,
        "message": f"Request {request_id} has been {body.action}d",
    }


@app.post("/api/upload-doc")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a policy document (.txt, .pdf, .docx) and index it in the vector store.
    """
    allowed_types = {
        "text/plain", "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    allowed_extensions = {".txt", ".pdf", ".docx"}

    filename = file.filename or "uploaded_document.txt"
    ext = os.path.splitext(filename)[1].lower()

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: .txt, .pdf, .docx"
        )

    content = await file.read()

    # Extract text based on file type
    if ext == ".txt":
        text = content.decode("utf-8", errors="replace")
    elif ext == ".pdf":
        try:
            import io
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            raise HTTPException(status_code=400, detail="PDF support requires pypdf. Upload a .txt file instead.")
    elif ext == ".docx":
        try:
            import io
            import docx
            doc = docx.Document(io.BytesIO(content))
            text = "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            raise HTTPException(status_code=400, detail="DOCX support requires python-docx. Upload a .txt file instead.")

    if not text.strip():
        raise HTTPException(status_code=400, detail="Document appears to be empty or unreadable")

    # Index in vector store
    chunk_count = add_document_to_store(text, filename)

    # Save to DB
    doc = save_document(db, filename, chunk_count)

    return {
        "id": doc.id,
        "filename": filename,
        "chunk_count": chunk_count,
        "indexed_at": doc.indexed_at.isoformat(),
        "message": f"Successfully indexed {filename} ({chunk_count} chunks)",
    }


@app.get("/api/recent-activity")
def recent_activity(db: Session = Depends(get_db)):
    """Return the last 10 processed requests."""
    requests = get_recent_activity(db, limit=10)
    return [
        {
            "id": r.id,
            "request_type": r.request_type,
            "input_text": r.input_text[:150] + "..." if len(r.input_text) > 150 else r.input_text,
            "confidence": round(r.confidence, 3),
            "status": r.status,
            "human_review_required": r.human_review_required,
            "time_saved": r.time_saved,
            "redacted": r.redacted,
            "created_at": r.created_at.isoformat(),
        }
        for r in requests
    ]


@app.get("/api/documents")
def list_documents(db: Session = Depends(get_db)):
    """Return all indexed documents."""
    docs = get_all_documents(db)
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "chunk_count": d.chunk_count,
            "indexed_at": d.indexed_at.isoformat(),
        }
        for d in docs
    ]
