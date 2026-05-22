"""Chroma document store factory. Persists to disk so the index survives restarts."""
from haystack_integrations.document_stores.chroma import ChromaDocumentStore

from config import CHROMA_DIR, COLLECTION


def get_store() -> ChromaDocumentStore:
    """Return a Chroma store that persists to CHROMA_DIR."""
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return ChromaDocumentStore(
        collection_name=COLLECTION,
        persist_path=str(CHROMA_DIR),
    )
