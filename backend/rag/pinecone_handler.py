"""
rag/pinecone_handler.py
Vector store handler for Policy Q&A.
Uses Pinecone v5+ if credentials are set; falls back to simple keyword search.
"""

import os
import logging
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 100

# Module-level state
_chunks: list[Document] = []       # All document chunks (always populated)
_pinecone_store = None             # Set only if Pinecone is configured


def _load_sample_docs() -> list[Document]:
    """Load and chunk the three sample policy documents on disk."""
    sample_dir = Path(__file__).parent.parent / "sample_docs"
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    all_chunks = []
    for txt_file in sorted(sample_dir.glob("*.txt")):
        text = txt_file.read_text(encoding="utf-8")
        chunks = splitter.create_documents(
            [text],
            metadatas=[{"source": txt_file.name}],
        )
        all_chunks.extend(chunks)
        logger.info("Loaded %d chunks from %s", len(chunks), txt_file.name)
    return all_chunks


def _keyword_search(query: str, docs: list[Document], k: int = 4) -> list[Document]:
    """
    Simple keyword-overlap search — no embeddings required.
    Works well for policy documents where terminology is specific.
    """
    query_words = set(query.lower().split())
    scored = []
    for doc in docs:
        content_words = set(doc.page_content.lower().split())
        score = len(query_words & content_words)
        scored.append((score, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in scored[:k]]


def _build_pinecone_store(docs: list[Document], api_key: str, index_name: str):
    """Build or connect to a Pinecone vector store using the v5+ API."""
    from pinecone import Pinecone, ServerlessSpec
    from langchain_pinecone import PineconeVectorStore

    # Embeddings: try HuggingFace, fall back to OpenAI-compatible if unavailable
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    except Exception:
        raise RuntimeError(
            "HuggingFace embeddings not available. "
            "Install sentence-transformers: pip install sentence-transformers"
        )

    pc = Pinecone(api_key=api_key)

    # Check if index exists (v5+ API)
    existing_names = [idx.name for idx in pc.list_indexes()]
    if index_name not in existing_names:
        pc.create_index(
            name=index_name,
            dimension=384,          # all-MiniLM-L6-v2 outputs 384-dim vectors
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        logger.info("Created Pinecone index: %s", index_name)

    store = PineconeVectorStore.from_documents(
        docs, embeddings, index_name=index_name
    )
    logger.info("Pinecone store initialized (%d chunks)", len(docs))
    return store


def init_vector_store():
    """
    Load sample docs into memory. Optionally connect to Pinecone.
    Called once on FastAPI startup.
    """
    global _chunks, _pinecone_store

    _chunks = _load_sample_docs()
    logger.info("Loaded %d total chunks into memory", len(_chunks))

    pinecone_key = os.getenv("PINECONE_API_KEY")
    index_name = os.getenv("PINECONE_INDEX_NAME", "careflow-ai")

    if pinecone_key:
        try:
            _pinecone_store = _build_pinecone_store(_chunks, pinecone_key, index_name)
        except Exception as e:
            logger.warning("Pinecone init failed (%s) — using keyword search fallback", e)
    else:
        logger.info("No PINECONE_API_KEY set — using keyword search for Policy Q&A")


def add_document_to_store(text: str, filename: str) -> int:
    """Chunk and add a new document. Returns chunk count."""
    global _chunks

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    new_chunks = splitter.create_documents(
        [text], metadatas=[{"source": filename}]
    )
    _chunks.extend(new_chunks)

    # Also add to Pinecone if configured
    if _pinecone_store is not None:
        try:
            _pinecone_store.add_documents(new_chunks)
        except Exception as e:
            logger.warning("Failed to add to Pinecone: %s", e)

    return len(new_chunks)


def similarity_search(query: str, k: int = 4) -> list[Document]:
    """Retrieve top-k relevant document chunks for a query."""
    if _pinecone_store is not None:
        try:
            return _pinecone_store.similarity_search(query, k=k)
        except Exception as e:
            logger.warning("Pinecone search failed (%s), falling back to keyword search", e)

    return _keyword_search(query, _chunks, k=k)
