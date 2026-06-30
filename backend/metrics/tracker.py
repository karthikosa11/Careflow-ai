"""
metrics/tracker.py
SQLAlchemy models and metrics aggregation for CareFlow AI.
Uses SQLite stored at backend/careflow.db.
"""

import os
from datetime import datetime, date, timedelta
from typing import Optional
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Boolean,
    DateTime, Text, func
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# Database file lives next to this package
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "careflow.db")
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


# ── Models ────────────────────────────────────────────────────────────────────

class Request(Base):
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_type = Column(String(50), nullable=False)          # HR_INQUIRY, etc.
    input_text = Column(Text, nullable=False)
    response = Column(Text, nullable=True)
    confidence = Column(Float, nullable=False, default=0.0)
    human_review_required = Column(Boolean, default=False)
    # PENDING → APPROVED / REJECTED / COMPLETED
    status = Column(String(20), default="COMPLETED")
    time_saved = Column(Integer, default=0)                    # minutes
    redacted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    chunk_count = Column(Integer, default=0)
    indexed_at = Column(DateTime, default=datetime.utcnow)


class RedactionLog(Base):
    __tablename__ = "redaction_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(Integer, nullable=True)
    patterns_matched = Column(String(500), nullable=True)      # comma-separated pattern names
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(engine)


# ── CRUD helpers ──────────────────────────────────────────────────────────────

def save_request(
    db: Session,
    request_type: str,
    input_text: str,
    response: str,
    confidence: float,
    human_review_required: bool,
    time_saved: int = 0,
    redacted: bool = False,
) -> Request:
    status = "PENDING" if human_review_required else "COMPLETED"
    req = Request(
        request_type=request_type,
        input_text=input_text,
        response=response,
        confidence=confidence,
        human_review_required=human_review_required,
        status=status,
        time_saved=time_saved,
        redacted=redacted,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


def log_redaction(db: Session, request_id: int, patterns: list[str]):
    entry = RedactionLog(
        request_id=request_id,
        patterns_matched=",".join(patterns),
    )
    db.add(entry)
    db.commit()


def save_document(db: Session, filename: str, chunk_count: int) -> Document:
    doc = Document(filename=filename, chunk_count=chunk_count)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def get_pending_requests(db: Session) -> list[Request]:
    return db.query(Request).filter(Request.status == "PENDING").order_by(Request.created_at.desc()).all()


def get_recent_activity(db: Session, limit: int = 10) -> list[Request]:
    return db.query(Request).order_by(Request.created_at.desc()).limit(limit).all()


def update_request_status(db: Session, request_id: int, action: str, edited_response: Optional[str] = None) -> Optional[Request]:
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req:
        return None
    if action == "approve":
        req.status = "APPROVED"
    elif action == "reject":
        req.status = "REJECTED"
    elif action == "edit":
        req.status = "APPROVED"
        if edited_response:
            req.response = edited_response
    db.commit()
    db.refresh(req)
    return req


# ── Metrics aggregation ───────────────────────────────────────────────────────

def get_metrics(db: Session) -> dict:
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    total_today = db.query(func.count(Request.id)).filter(
        func.date(Request.created_at) == today
    ).scalar() or 0

    total_week = db.query(func.count(Request.id)).filter(
        func.date(Request.created_at) >= week_start
    ).scalar() or 0

    total_all = db.query(func.count(Request.id)).scalar() or 0

    time_saved_total = db.query(func.sum(Request.time_saved)).scalar() or 0

    pending_count = db.query(func.count(Request.id)).filter(
        Request.status == "PENDING"
    ).scalar() or 0

    # Human review rate (% of all requests flagged)
    flagged = db.query(func.count(Request.id)).filter(
        Request.human_review_required == True
    ).scalar() or 0
    review_rate = round((flagged / total_all * 100), 1) if total_all > 0 else 0

    # Approved count for approval rate
    approved = db.query(func.count(Request.id)).filter(
        Request.status == "APPROVED"
    ).scalar() or 0
    approval_rate = round((approved / flagged * 100), 1) if flagged > 0 else 100.0

    # Breakdown by type
    type_counts = (
        db.query(Request.request_type, func.count(Request.id))
        .group_by(Request.request_type)
        .all()
    )
    by_type = [{"type": t, "count": c} for t, c in type_counts]

    # Daily trend — last 7 days
    daily_trend = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = db.query(func.count(Request.id)).filter(
            func.date(Request.created_at) == day
        ).scalar() or 0
        daily_trend.append({"date": day.strftime("%b %d"), "requests": count})

    return {
        "total_today": total_today,
        "total_week": total_week,
        "total_all": total_all,
        "time_saved_minutes": time_saved_total,
        "pending_count": pending_count,
        "review_rate": review_rate,
        "approval_rate": approval_rate,
        "by_type": by_type,
        "daily_trend": daily_trend,
    }


def get_all_documents(db: Session) -> list[Document]:
    return db.query(Document).order_by(Document.indexed_at.desc()).all()
