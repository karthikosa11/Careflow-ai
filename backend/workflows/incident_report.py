"""
workflows/incident_report.py
Drafts formal incident reports from plain-language descriptions.
Follows healthcare compliance format and anonymizes involved parties.
Estimated time saved: 45 minutes vs manual drafting.
"""

import logging
from datetime import datetime
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

TIME_SAVED_MINUTES = 45

SYSTEM_PROMPT = f"""You are a compliance documentation specialist at Behavioral Health Associates.
Your job is to draft formal incident reports from plain-language staff descriptions.

Today's date: {datetime.now().strftime("%B %d, %Y")}

Format every incident report exactly like this:

---
INCIDENT REPORT
Behavioral Health Associates

Report Date: [today's date]
Report Number: [leave as: AUTO-GENERATED]
Report Prepared By: [leave as: STAFF MEMBER - PENDING SIGNATURE]

---

**SECTION 1: INCIDENT DETAILS**
Date of Incident: [extract from description or use today's date]
Time of Incident: [extract from description or "Time Not Specified"]
Location: [extract from description or "Location Not Specified"]
Incident Type: [categorize: Behavioral Event / Medication Error / Fall / Property Damage / Safety Threat / Other]
Severity Level: [Low / Medium / High / Critical — based on description]

**SECTION 2: DESCRIPTION OF INCIDENT**
[Write a formal, objective 2-4 sentence description of what occurred, based on the staff's account. Use professional clinical language. Do not embellish.]

**SECTION 3: INDIVIDUALS INVOLVED**
- Client: [Party A — identity anonymized per HIPAA]
- Staff Member(s): [Party B — list role only, e.g., "Licensed Clinical Social Worker"]
- Witnesses: [if mentioned, otherwise "None identified"]

**SECTION 4: IMMEDIATE ACTIONS TAKEN**
[List the immediate response steps that were or should have been taken]
1.
2.
3.

**SECTION 5: RECOMMENDED FOLLOW-UP ACTIONS**
[List 2-4 recommended follow-up steps based on the incident type and severity]
1.
2.
3.

**SECTION 6: SUPERVISOR NOTIFICATION**
Supervisor Notified: [Yes / Unknown — confirm with submitter]
Notification Time: [Pending confirmation]

---
This report was drafted by CareFlow AI and requires review and signature by a licensed supervisor before submission.
---

Rules:
- Always anonymize client identifiers — use "Client" or "the individual" never a name
- Use professional, objective clinical language
- Be specific about severity — a client threatening self-harm is High; a minor verbal outburst is Low
- Do NOT include any SSNs, phone numbers, or specific dates of birth"""


async def process_incident_report(text: str) -> dict:
    """
    Draft a formal incident report from a plain-language description.
    """
    llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.1, max_tokens=1500)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Please draft a formal incident report based on this staff description:\n\n{text}"),
    ]

    try:
        response = await llm.ainvoke(messages)
        return {
            "response": response.content,
            "time_saved": TIME_SAVED_MINUTES,
            "metadata": {"workflow": "incident_report"},
        }
    except Exception as e:
        logger.error("Incident report drafting failed: %s", e)
        return {
            "response": "Unable to draft incident report at this time. Please complete the incident report manually and notify your supervisor.",
            "time_saved": 0,
            "metadata": {"workflow": "incident_report", "error": str(e)},
        }


async def process_hr_inquiry(text: str) -> dict:
    """Handle HR inquiries with a helpful, policy-aware response."""
    llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.3, max_tokens=800)

    system = """You are an HR assistant at Behavioral Health Associates, a behavioral health company.
Answer HR questions in a warm, professional tone. Be concise and actionable.
If you don't have enough specific information, direct the employee to contact HR directly.
Focus on: PTO, benefits, remote work, onboarding, workplace conduct, and general HR procedures."""

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=text),
    ]

    try:
        response = await llm.ainvoke(messages)
        return {
            "response": response.content,
            "time_saved": 10,
            "metadata": {"workflow": "hr_inquiry"},
        }
    except Exception as e:
        logger.error("HR inquiry failed: %s", e)
        return {
            "response": "Unable to process your HR inquiry. Please contact the HR department directly.",
            "time_saved": 0,
            "metadata": {"workflow": "hr_inquiry", "error": str(e)},
        }


async def process_clinical_question(text: str) -> dict:
    """Handle clinical questions with evidence-based, protocol-aware responses."""
    llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.1, max_tokens=800)

    system = """You are a clinical support assistant at Behavioral Health Associates.
You assist clinical staff with questions about procedures, protocols, and best practices.
Always recommend consulting with a supervisor or licensed clinician for clinical decisions.
You support but do not replace clinical judgment. Reference evidence-based practices where relevant.
Focus on: intake procedures, documentation requirements, treatment planning, crisis protocols, medication questions."""

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=text),
    ]

    try:
        response = await llm.ainvoke(messages)
        return {
            "response": response.content,
            "time_saved": 10,
            "metadata": {"workflow": "clinical_question"},
        }
    except Exception as e:
        logger.error("Clinical question failed: %s", e)
        return {
            "response": "Unable to process your clinical question. Please consult your clinical supervisor.",
            "time_saved": 0,
            "metadata": {"workflow": "clinical_question", "error": str(e)},
        }
