"""
workflows/intake_router.py
Routes classified requests to the appropriate workflow node.
Used by LangGraph as the conditional edge router.
"""


def route_request(state: dict) -> str:
    """
    Determine which workflow node to run based on classified category.
    Returns the name of the next LangGraph node.
    """
    category = state.get("request_type", "HR_INQUIRY")

    routing_map = {
        "HR_INQUIRY": "hr_workflow",
        "CLINICAL_QUESTION": "clinical_workflow",
        "INCIDENT_REPORT": "incident_workflow",
        "MEETING_NOTES": "meeting_workflow",
        "POLICY_QUESTION": "policy_workflow",
    }

    return routing_map.get(category, "hr_workflow")
