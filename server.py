"""FastAPI server exposing the RAG pipeline + serving the web UI."""
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from rag.pipelines import build_query_pipeline


app = FastAPI(title="LM Studio RAG")

# Build the pipeline once at startup. The SentenceTransformer model and Chroma
# connection are reused across requests.
print("⚙️  Building query pipeline (first run downloads the embedding model)...")
query_pipe = build_query_pipeline()
print("✅ Pipeline ready.")


# --- Schemas ---------------------------------------------------------------
class AskRequest(BaseModel):
    question: str


class Source(BaseModel):
    file: str
    snippet: str
    score: Optional[float] = None


class AskResponse(BaseModel):
    answer: str
    sources: List[Source]


# --- Endpoints -------------------------------------------------------------
@app.post("/api/ask", response_model=AskResponse)
def ask(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(400, "Empty question")

    # Special ping used by the UI to check liveness
    if req.question == "__ping__":
        return AskResponse(answer="pong", sources=[])

    result = query_pipe.run(
        {
            "embedder": {"text": req.question},
            "prompt": {"question": req.question},
        },
        include_outputs_from={"retriever"},
    )

    answer = result["llm"]["replies"][0]
    docs = result["retriever"]["documents"]

    sources = [
        Source(
            file=Path(d.meta.get("file_path", "unknown")).name,
            snippet=(d.content or "")[:280],
            score=d.score,
        )
        for d in docs
    ]

    return AskResponse(answer=answer, sources=sources)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# --- Static UI -------------------------------------------------------------
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
