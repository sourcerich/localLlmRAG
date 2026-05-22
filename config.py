"""Centralized configuration. Reads from .env / environment variables with defaults."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Paths -----------------------------------------------------------------
ROOT = Path(__file__).parent
DOCS_DIR = Path(os.getenv("DOCS_DIR", ROOT / "docs"))
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", ROOT / "chroma_store"))

# --- Vector store ----------------------------------------------------------
COLLECTION = os.getenv("CHROMA_COLLECTION", "rag_docs")

# --- Embedding model (runs locally via sentence-transformers) --------------
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# --- LM Studio (OpenAI-compatible local server) ----------------------------
# In LM Studio: load a model, open the "Local Server" tab, click Start Server.
# The base URL is shown there. Default is http://localhost:1234/v1.
LMSTUDIO_BASE_URL = os.getenv("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
LMSTUDIO_MODEL = os.getenv("LMSTUDIO_MODEL", "local-model")  # see LM Studio server logs
LMSTUDIO_API_KEY = os.getenv("LMSTUDIO_API_KEY", "lm-studio")  # any non-empty string

# --- Chunking --------------------------------------------------------------
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "220"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "40"))

# --- Retrieval -------------------------------------------------------------
TOP_K = int(os.getenv("TOP_K", "5"))

# --- Generation ------------------------------------------------------------
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "800"))
