"""
guardrails/hipaa_filter.py
Regex-based HIPAA PII detection and redaction.
Runs on all AI output before it is returned to the user.
"""

import re
import logging

logger = logging.getLogger(__name__)

# ── PII patterns ──────────────────────────────────────────────────────────────

PATTERNS = {
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PHONE": re.compile(
        r"\b(\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"
    ),
    "EMAIL": re.compile(
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
    ),
    "DOB": re.compile(
        r"\b(0?[1-9]|1[0-2])[\/\-](0?[1-9]|[12]\d|3[01])[\/\-](\d{4}|\d{2})\b"
    ),
    "MRN": re.compile(r"\bMRN[:\s#]*\d{4,10}\b", re.IGNORECASE),
    "ZIP": re.compile(r"\b\d{5}(?:-\d{4})?\b"),
}

# Redaction placeholder
REDACTED = "[REDACTED]"


def redact_pii(text: str) -> tuple[str, list[str]]:
    """
    Scan text for PII patterns and replace with [REDACTED].
    Returns (redacted_text, list_of_matched_pattern_names).
    """
    matched_patterns = []

    for name, pattern in PATTERNS.items():
        if pattern.search(text):
            matched_patterns.append(name)
            text = pattern.sub(REDACTED, text)

    if matched_patterns:
        logger.info("HIPAA filter redacted patterns: %s", matched_patterns)

    return text, matched_patterns


def filter_output(response: str) -> dict:
    """
    Main entry point called by the LangGraph hipaa_filter node.
    Returns dict with cleaned response and metadata.
    """
    cleaned, matched = redact_pii(response)
    return {
        "response": cleaned,
        "redacted": len(matched) > 0,
        "patterns_matched": matched,
    }
