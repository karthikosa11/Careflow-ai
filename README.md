# CareFlow AI — Healthcare Admin Workflow Automation Platform

A full-stack AI automation platform built for behavioral health organizations. CareFlow AI uses LangGraph, LangChain, and Claude to automate administrative workflows — from HR inquiries to incident report drafting — while enforcing HIPAA guardrails and surfacing every output for human review when AI confidence is low.

---

## What It Demonstrates

| Capability | Implementation |
|---|---|
| **LangGraph orchestration** | Multi-node state machine routing requests through typed workflows |
| **RAG (Retrieval-Augmented Generation)** | Pinecone vector store (in-memory fallback) for grounded policy Q&A |
| **HIPAA guardrails** | Regex-based PII redaction before any output reaches the user |
| **Human-in-the-loop** | Low-confidence outputs flagged for review; approve/edit/reject UI |
| **AI classification** | Claude classifies free-text into 5 behavioral health workflow categories |
| **Metrics & observability** | SQLite logging of all requests, time saved, and review rates |
| **Production patterns** | FastAPI + React + TypeScript, async workflows, Vite proxy, error handling |

---

## Tech Stack

**Backend**
- Python 3.11+ · FastAPI · Uvicorn
- LangGraph 0.2 · LangChain 0.2 · LangChain-Anthropic
- Claude API (`claude-sonnet-4-6`)
- Pinecone (vector store) with in-memory fallback
- SQLite via SQLAlchemy
- HIPAA PII regex filter

**Frontend**
- React 18 · TypeScript · Vite
- Tailwind CSS · Recharts · Axios · lucide-react
- React Router v6

---

## Setup Instructions

### Prerequisites
- Python 3.11+
- Node.js 18+
- An Anthropic API key

### 1. Clone / Navigate to the project
```bash
cd "CareFlow AI"
```

### 2. Backend Setup
```bash
cd backend

# Install Python dependencies
pip install -r ../requirements.txt

# Set up environment variables
cp ../.env.example ../.env
# Edit .env and add your ANTHROPIC_API_KEY
```

Optional: Add `PINECONE_API_KEY` and `PINECONE_INDEX_NAME` to `.env` to use Pinecone. Without it, an in-memory vector store is used automatically.

### 3. Start the Backend
```bash
# From the backend/ directory
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`. The three sample policy documents are indexed automatically on startup.

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

The UI will be available at `http://localhost:3000`.

---

## How to Run Locally

1. Start backend: `cd backend && uvicorn main:app --reload --port 8000`
2. Start frontend: `cd frontend && npm run dev`
3. Open `http://localhost:3000` in your browser
4. Go to **Submit Request** and try one of the example prompts below

### Example Prompts to Try

**HR Inquiry:**
> "I've been here for 3 years. How many PTO days do I accrue and can I carry them over?"

**Policy Q&A (RAG):**
> "What are the HIPAA requirements for sending client information by email?"

**Meeting Notes:**
> "Team meeting Jan 15: Sarah will complete the intake assessment by Friday. Dr. Chen needs to review the new medication protocol by EOD Wednesday. We decided to move group therapy to Monday mornings. Jake flagged that the crisis documentation forms need updating."

**Incident Report:**
> "This afternoon at around 2:30pm a client in the IOP group became very agitated after another group member made a comment, stood up abruptly and knocked over a chair. No one was injured. The client then walked out of the group room. Staff followed and the client calmed down after about 10 minutes."

**Clinical Question:**
> "What level of care criteria should I use when determining if a client needs IOP versus standard outpatient?"

---

## Key Features

### 1. Request Classification
Claude classifies any free-text request into one of 5 categories. Includes confidence scoring — items under 85% are automatically flagged for human review.

### 2. Meeting Notes Automation
Paste a meeting transcript and get structured action items, owners, deadlines, and decisions in seconds. Saves ~30 minutes per meeting.

### 3. Policy Q&A with RAG
Staff can ask questions about HR, clinical, or compliance policies. The system retrieves the most relevant policy document chunks and generates a cited, grounded answer.

### 4. Incident Report Drafting
Converts plain-language incident descriptions into HIPAA-compliant formal reports with severity classification, anonymized parties, and recommended follow-up actions.

### 5. Human-in-the-Loop Review
All outputs with AI confidence below 85% are queued for human review. Reviewers can approve, edit, or reject from the Pending Review page.

### 6. HIPAA Guardrails
Every AI output passes through a PII redaction filter that detects and replaces SSNs, phone numbers, email addresses, dates of birth, and medical record numbers with `[REDACTED]`.

### 7. Metrics Dashboard
Tracks total requests, time saved, pending review queue size, approval rates, and daily trends — all stored in SQLite.

---

## Project Structure

```
CareFlow AI/
├── backend/
│   ├── main.py                    # FastAPI app + all endpoints
│   ├── graph/
│   │   └── automation_graph.py   # LangGraph state machine
│   ├── workflows/
│   │   ├── classifier.py         # Claude request classification
│   │   ├── intake_router.py      # Conditional edge router
│   │   ├── meeting_notes.py      # Meeting transcript processing
│   │   ├── policy_qa.py          # RAG-powered policy Q&A
│   │   └── incident_report.py    # Incident report + HR/clinical handlers
│   ├── rag/
│   │   └── pinecone_handler.py   # Vector store (Pinecone + in-memory fallback)
│   ├── guardrails/
│   │   └── hipaa_filter.py       # PII detection and redaction
│   ├── metrics/
│   │   └── tracker.py            # SQLAlchemy models + aggregation
│   └── sample_docs/              # 3 realistic behavioral health policy docs
├── frontend/
│   └── src/
│       ├── components/            # 5 page components + Layout
│       └── types/index.ts         # Shared TypeScript interfaces
├── requirements.txt
├── .env.example
└── README.md
```

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/process` | Run AI workflow on a staff request |
| `GET` | `/api/metrics` | Dashboard metrics summary |
| `GET` | `/api/pending-review` | Flagged items awaiting review |
| `POST` | `/api/review/{id}` | Approve / reject / edit a flagged item |
| `POST` | `/api/upload-doc` | Upload and index a policy document |
| `GET` | `/api/recent-activity` | Last 10 processed requests |
| `GET` | `/api/documents` | List all indexed documents |
| `GET` | `/api/health` | Health check |

---

## Screenshots

> _Add screenshots here after running the application locally._

- Dashboard with metrics cards and Recharts visualizations
- Submit Request with AI response and confidence bar
- Pending Review queue with approve/edit/reject controls
- Upload Documents with drag-and-drop interface
