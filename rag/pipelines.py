"""Builds the indexing and query pipelines.

There are two pipelines:

1. Indexing pipeline (`build_indexing_pipeline`):
       file sources
            │
       FileTypeRouter ──► PyPDFToDocument
                     ──► TextFileToDocument
                     ──► MarkdownToDocument
                            │
                       DocumentJoiner
                            │
                       DocumentCleaner
                            │
                       DocumentSplitter (chunk into ~CHUNK_SIZE word windows)
                            │
                       SentenceTransformersDocumentEmbedder (local embed model)
                            │
                       DocumentWriter ──► Chroma

2. Query pipeline (`build_query_pipeline`):
       question
            │
       SentenceTransformersTextEmbedder
            │
       ChromaEmbeddingRetriever ──► PromptBuilder ──► OpenAIGenerator (LM Studio)
"""
from typing import Callable, Optional

from haystack import Pipeline
from haystack.components.builders import PromptBuilder
from haystack.components.converters import (
    MarkdownToDocument,
    PyPDFToDocument,
    TextFileToDocument,
)
from haystack.components.embedders import (
    SentenceTransformersDocumentEmbedder,
    SentenceTransformersTextEmbedder,
)
from haystack.components.generators import OpenAIGenerator
from haystack.components.joiners import DocumentJoiner
from haystack.components.preprocessors import DocumentCleaner, DocumentSplitter
from haystack.components.routers import FileTypeRouter
from haystack.components.writers import DocumentWriter
from haystack.utils import Secret
from haystack_integrations.components.retrievers.chroma import ChromaEmbeddingRetriever

from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBED_MODEL,
    LMSTUDIO_API_KEY,
    LMSTUDIO_BASE_URL,
    LMSTUDIO_MODEL,
    MAX_TOKENS,
    TEMPERATURE,
    TOP_K,
)
from rag.store import get_store


RAG_TEMPLATE = """You are a careful research assistant. Answer the user's question using ONLY the context below. If the context does not contain the answer, say "I could not find this in the provided documents." Be concise but complete. Cite source filenames in parentheses when you use them.

Context:
{% for doc in documents %}
---
[Source: {{ doc.meta.file_path | default('unknown') }}]
{{ doc.content }}
{% endfor %}

Question: {{ question }}

Answer:"""


def build_indexing_pipeline() -> Pipeline:
    """Pipeline that takes a list of file paths and indexes them into Chroma."""
    store = get_store()

    pipe = Pipeline()
    pipe.add_component(
        "router",
        FileTypeRouter(mime_types=["application/pdf", "text/plain", "text/markdown"]),
    )
    pipe.add_component("pdf_converter", PyPDFToDocument())
    pipe.add_component("text_converter", TextFileToDocument())
    pipe.add_component("md_converter", MarkdownToDocument())
    pipe.add_component("joiner", DocumentJoiner())
    pipe.add_component("cleaner", DocumentCleaner())
    pipe.add_component(
        "splitter",
        DocumentSplitter(
            split_by="word",
            split_length=CHUNK_SIZE,
            split_overlap=CHUNK_OVERLAP,
        ),
    )
    pipe.add_component(
        "embedder",
        SentenceTransformersDocumentEmbedder(model=EMBED_MODEL),
    )
    pipe.add_component("writer", DocumentWriter(document_store=store))

    pipe.connect("router.application/pdf", "pdf_converter.sources")
    pipe.connect("router.text/plain", "text_converter.sources")
    pipe.connect("router.text/markdown", "md_converter.sources")
    pipe.connect("pdf_converter.documents", "joiner.documents")
    pipe.connect("text_converter.documents", "joiner.documents")
    pipe.connect("md_converter.documents", "joiner.documents")
    pipe.connect("joiner.documents", "cleaner.documents")
    pipe.connect("cleaner.documents", "splitter.documents")
    pipe.connect("splitter.documents", "embedder.documents")
    pipe.connect("embedder.documents", "writer.documents")

    return pipe


def build_query_pipeline(
    streaming_callback: Optional[Callable] = None,
) -> Pipeline:
    """Pipeline that takes a question and returns an LLM answer + retrieved docs."""
    store = get_store()

    pipe = Pipeline()
    pipe.add_component(
        "embedder",
        SentenceTransformersTextEmbedder(model=EMBED_MODEL),
    )
    pipe.add_component(
        "retriever",
        ChromaEmbeddingRetriever(document_store=store, top_k=TOP_K),
    )
    pipe.add_component("prompt", PromptBuilder(template=RAG_TEMPLATE))
    pipe.add_component(
        "llm",
        OpenAIGenerator(
            api_key=Secret.from_token(LMSTUDIO_API_KEY),
            model=LMSTUDIO_MODEL,
            api_base_url=LMSTUDIO_BASE_URL,
            streaming_callback=streaming_callback,
            generation_kwargs={
                "temperature": TEMPERATURE,
                "max_tokens": MAX_TOKENS,
            },
        ),
    )

    pipe.connect("embedder.embedding", "retriever.query_embedding")
    pipe.connect("retriever.documents", "prompt.documents")
    pipe.connect("prompt", "llm")

    return pipe
