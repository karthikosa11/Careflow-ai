"""
graph/automation_graph.py
LangGraph state machine orchestrating the full CareFlow AI workflow.

Flow:
  classify_request
       ↓
     route  (conditional edge)
       ↓
  [hr_workflow | clinical_workflow | incident_workflow | meeting_workflow | policy_workflow]
       ↓
  hipaa_filter
       ↓
  human_review_check
       ↓
  log_metrics  (END)
"""

import logging
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from workflows.classifier import classify_request
from workflows.intake_router import route_request
from workflows.meeting_notes import process_meeting_notes
from workflows.policy_qa import process_policy_qa
from workflows.incident_report import (
    process_incident_report,
    process_hr_inquiry,
    process_clinical_question,
)
from guardrails.hipaa_filter import filter_output

logger = logging.getLogger(__name__)


# ── State definition ──────────────────────────────────────────────────────────

class WorkflowState(TypedDict):
    input_text: str
    request_type: str               # Classified or user-provided category
    confidence: float
    reasoning: str
    response: str
    human_review_required: bool
    redacted: bool
    patterns_matched: list
    time_saved: int                 # Estimated minutes saved
    metadata: dict
    error: Optional[str]


# ── Node functions ────────────────────────────────────────────────────────────

async def node_classify_request(state: WorkflowState) -> WorkflowState:
    """Classify the incoming request using Claude."""
    result = await classify_request(
        text=state["input_text"],
        hint=state.get("request_type"),  # May be None for auto-classify
    )
    return {
        **state,
        "request_type": result["category"],
        "confidence": result["confidence"],
        "reasoning": result["reasoning"],
        "human_review_required": result["human_review_required"],
    }


async def node_hr_workflow(state: WorkflowState) -> WorkflowState:
    """Handle HR inquiries."""
    result = await process_hr_inquiry(state["input_text"])
    return {**state, **result}


async def node_clinical_workflow(state: WorkflowState) -> WorkflowState:
    """Handle clinical questions."""
    result = await process_clinical_question(state["input_text"])
    return {**state, **result}


async def node_incident_workflow(state: WorkflowState) -> WorkflowState:
    """Draft incident reports."""
    result = await process_incident_report(state["input_text"])
    return {**state, **result}


async def node_meeting_workflow(state: WorkflowState) -> WorkflowState:
    """Process meeting notes/transcripts."""
    result = await process_meeting_notes(state["input_text"])
    return {**state, **result}


async def node_policy_workflow(state: WorkflowState) -> WorkflowState:
    """Answer policy questions using RAG."""
    result = await process_policy_qa(state["input_text"])
    return {**state, **result}


async def node_hipaa_filter(state: WorkflowState) -> WorkflowState:
    """Run HIPAA PII redaction on the generated response."""
    if not state.get("response"):
        return state

    result = filter_output(state["response"])
    return {
        **state,
        "response": result["response"],
        "redacted": result["redacted"],
        "patterns_matched": result["patterns_matched"],
    }


async def node_human_review_check(state: WorkflowState) -> WorkflowState:
    """Determine if human review is required (confidence < 0.85)."""
    requires_review = state.get("confidence", 1.0) < 0.85
    return {**state, "human_review_required": requires_review}


async def node_log_metrics(state: WorkflowState) -> WorkflowState:
    """Final node — metrics are logged by the API layer after graph completion."""
    logger.info(
        "Workflow complete: type=%s, confidence=%.2f, review=%s, time_saved=%dmin",
        state.get("request_type"),
        state.get("confidence", 0),
        state.get("human_review_required"),
        state.get("time_saved", 0),
    )
    return state


# ── Router function for conditional edges ────────────────────────────────────

def router(state: WorkflowState) -> str:
    """Return the next node name based on classified request type."""
    return route_request(state)


# ── Build the graph ───────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(WorkflowState)

    # Register all nodes
    graph.add_node("classify_request", node_classify_request)
    graph.add_node("hr_workflow", node_hr_workflow)
    graph.add_node("clinical_workflow", node_clinical_workflow)
    graph.add_node("incident_workflow", node_incident_workflow)
    graph.add_node("meeting_workflow", node_meeting_workflow)
    graph.add_node("policy_workflow", node_policy_workflow)
    graph.add_node("hipaa_filter", node_hipaa_filter)
    graph.add_node("human_review_check", node_human_review_check)
    graph.add_node("log_metrics", node_log_metrics)

    # Entry point
    graph.set_entry_point("classify_request")

    # After classification, route to the correct workflow
    graph.add_conditional_edges(
        "classify_request",
        router,
        {
            "hr_workflow": "hr_workflow",
            "clinical_workflow": "clinical_workflow",
            "incident_workflow": "incident_workflow",
            "meeting_workflow": "meeting_workflow",
            "policy_workflow": "policy_workflow",
        },
    )

    # All workflows feed into hipaa_filter → human_review_check → log_metrics → END
    for node in ["hr_workflow", "clinical_workflow", "incident_workflow", "meeting_workflow", "policy_workflow"]:
        graph.add_edge(node, "hipaa_filter")

    graph.add_edge("hipaa_filter", "human_review_check")
    graph.add_edge("human_review_check", "log_metrics")
    graph.add_edge("log_metrics", END)

    return graph.compile()


# Compiled graph — imported by main.py
careflow_graph = build_graph()


async def run_workflow(input_text: str, request_type: str | None = None) -> WorkflowState:
    """
    Run the full CareFlow AI workflow for a given staff request.

    Args:
        input_text: The staff's free-text request or content
        request_type: Optional category hint (None = auto-classify)

    Returns:
        Final WorkflowState with all fields populated
    """
    initial_state: WorkflowState = {
        "input_text": input_text,
        "request_type": request_type or "",
        "confidence": 0.0,
        "reasoning": "",
        "response": "",
        "human_review_required": False,
        "redacted": False,
        "patterns_matched": [],
        "time_saved": 0,
        "metadata": {},
        "error": None,
    }

    final_state = await careflow_graph.ainvoke(initial_state)
    return final_state
