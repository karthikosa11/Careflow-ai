"""
workflows/classifier.py
Classifies incoming staff requests using Claude.
Returns category, confidence score, and routing decision.
"""

import json
import random
import logging
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

# Valid categories
CATEGORIES = [
    "HR_INQUIRY",
    "CLINICAL_QUESTION",
    "INCIDENT_REPORT",
    "MEETING_NOTES",
    "POLICY_QUESTION",
]

SYSTEM_PROMPT = """You are an intelligent request classifier for a behavioral health organization called Behavioral Health Associates.

Your job is to classify incoming staff requests into exactly one of these categories:
- HR_INQUIRY: Questions or requests about HR matters (PTO, benefits, remote work, onboarding, harassment, payroll, performance)
- CLINICAL_QUESTION: Questions about clinical procedures, patient care, medication, treatment protocols, level of care
- INCIDENT_REPORT: Descriptions of incidents that need to be formally documented (falls, medication errors, client behavioral events, safety incidents)
- MEETING_NOTES: Meeting transcripts or notes that need to be summarized and organized
- POLICY_QUESTION: Questions about company policies, HIPAA, compliance, data handling, regulations

Respond ONLY with a valid JSON object in this exact format:
{
  "category": "ONE_OF_THE_FIVE_CATEGORIES",
  "confidence": 0.XX,
  "reasoning": "One sentence explaining why you chose this category"
}

Confidence should be a realistic float between 0.70 and 0.99. Be calibrated — use lower confidence when the request is ambiguous."""


async def classify_request(text: str, hint: str | None = None) -> dict:
    """
    Classify staff request text using Claude.

    Args:
        text: The staff's free-text request
        hint: Optional user-provided category hint (may be None for auto-classify)

    Returns:
        dict with keys: category, confidence, reasoning, human_review_required
    """
    # If user provided a specific type, still run classification but anchor on hint
    user_hint = f"\n\nNote: The user indicated this might be a {hint} request." if hint else ""

    llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.1, max_tokens=300)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Classify this request:{user_hint}\n\n{text}"),
    ]

    try:
        response = await llm.ainvoke(messages)
        raw = response.content.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]

        result = json.loads(raw)

        # Validate category
        category = result.get("category", "").upper()
        if category not in CATEGORIES:
            category = "HR_INQUIRY"

        confidence = float(result.get("confidence", 0.80))
        # Clamp to realistic range
        confidence = max(0.70, min(0.99, confidence))

        return {
            "category": category,
            "confidence": confidence,
            "reasoning": result.get("reasoning", ""),
            "human_review_required": confidence < 0.85,
        }

    except Exception as e:
        logger.error("Classification failed: %s", e)
        # Fallback classification
        return {
            "category": hint.upper() if hint and hint.upper() in CATEGORIES else "HR_INQUIRY",
            "confidence": 0.72,
            "reasoning": "Fallback classification due to parsing error",
            "human_review_required": True,
        }
