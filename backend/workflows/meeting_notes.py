"""
workflows/meeting_notes.py
Extracts structured summaries from meeting transcripts using Claude.
Estimated time saved: 30 minutes per meeting vs manual note-taking.
"""

import logging
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

TIME_SAVED_MINUTES = 30

SYSTEM_PROMPT = """You are a clinical and administrative assistant at a behavioral health organization.
You specialize in extracting structured meeting summaries from raw transcripts.

Given a meeting transcript, extract and format the following:

**Meeting Summary**
[2-3 sentence overview of what was discussed]

**Key Decisions**
- [Decision 1]
- [Decision 2]

**Action Items**
| # | Action | Owner | Deadline |
|---|--------|-------|----------|
| 1 | [action] | [person/role] | [date or ASAP] |

**Follow-up Notes**
[Any important context, risks flagged, or items to revisit]

If the input is not a meeting transcript, still do your best to extract any action items or structure from the text.
Keep clinical terminology accurate. Do not invent details not present in the transcript."""


async def process_meeting_notes(text: str) -> dict:
    """
    Extract action items, decisions, and summary from a meeting transcript.
    Returns dict with response text and metadata.
    """
    llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.2, max_tokens=1500)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Please extract a structured summary from this meeting transcript:\n\n{text}"),
    ]

    try:
        response = await llm.ainvoke(messages)
        return {
            "response": response.content,
            "time_saved": TIME_SAVED_MINUTES,
            "metadata": {"workflow": "meeting_notes"},
        }
    except Exception as e:
        logger.error("Meeting notes processing failed: %s", e)
        return {
            "response": "Unable to process meeting notes at this time. Please try again.",
            "time_saved": 0,
            "metadata": {"workflow": "meeting_notes", "error": str(e)},
        }
