"""
workflows/policy_qa.py
RAG-powered Policy Q&A workflow.
Retrieves relevant document chunks from the vector store,
then uses Claude to generate a grounded, cited answer.
"""

import logging
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

from rag.pinecone_handler import similarity_search

logger = logging.getLogger(__name__)

TIME_SAVED_MINUTES = 15

SYSTEM_PROMPT = """You are a knowledgeable compliance and policy assistant at Behavioral Health Associates.
You answer staff questions about HR policies, clinical procedures, and HIPAA compliance.

You will be given relevant excerpts from official policy documents followed by a staff question.
Answer the question accurately based ONLY on the provided document excerpts.

Rules:
- Always cite which document your answer comes from (e.g., "According to the HR Policy Handbook...")
- If the documents don't contain enough information to fully answer the question, say so clearly
- Keep answers concise and practical for a busy healthcare worker
- Use plain language — avoid jargon where possible
- If the question involves a safety or compliance risk, emphasize urgency"""


async def process_policy_qa(text: str) -> dict:
    """
    Answer a policy question using RAG.
    Retrieves relevant document chunks and generates a cited answer.
    """
    # Retrieve relevant document chunks
    docs = similarity_search(text, k=4)

    if not docs:
        return {
            "response": "I couldn't find relevant policy information to answer your question. Please contact HR or the Compliance Officer directly.",
            "time_saved": 0,
            "metadata": {"workflow": "policy_qa", "sources": [], "chunks_used": 0},
        }

    # Build context from retrieved chunks
    context_parts = []
    sources = set()
    for i, doc in enumerate(docs):
        source = doc.metadata.get("source", "Policy Document")
        sources.add(source)
        context_parts.append(f"[Excerpt {i+1} from {source}]\n{doc.page_content}")

    context = "\n\n---\n\n".join(context_parts)

    llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0.1, max_tokens=1000)

    prompt = f"""Here are the relevant policy document excerpts:

{context}

---

Staff Question: {text}

Please answer based on the documents above."""

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    try:
        response = await llm.ainvoke(messages)
        return {
            "response": response.content,
            "time_saved": TIME_SAVED_MINUTES,
            "metadata": {
                "workflow": "policy_qa",
                "sources": list(sources),
                "chunks_used": len(docs),
            },
        }
    except Exception as e:
        logger.error("Policy Q&A failed: %s", e)
        return {
            "response": "Unable to retrieve policy information at this time. Please contact HR or Compliance directly.",
            "time_saved": 0,
            "metadata": {"workflow": "policy_qa", "error": str(e)},
        }
