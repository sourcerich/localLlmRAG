# rag.local — Haystack + LM Studio RAG app

A local Retrieval-Augmented Generation app that answers questions about your own documents. Built to mirror the kind of stack you'd ship at an enterprise like Milliman: a Python service that exposes a REST API, ready to be called from any frontend (or a .NET app).

**Stack**
- **Haystack 2.x** — pipeline orchestration
- **LM Studio** — local LLM runtime (Llama 3, Mistral, etc.) via OpenAI-compatible API
- **Chroma** — persistent local vector store
- **sentence-transformers** — local embedding model (`all-MiniLM-L6-v2`)
- **FastAPI** — REST API + static UI hosting
- **Vanilla JS/CSS** — single-page chat UI

## Architecture

```
       ┌──────────────────────┐
       │  Browser (chat UI)   │
       └──────────┬───────────┘
                  │ POST /api/ask
       ┌──────────▼───────────┐
       │  FastAPI (server.py) │
       └──────────┬───────────┘
                  │
       ┌──────────▼───────────┐
       │  Query pipeline      │
       │  (Haystack)          │
       └──────────┬───────────┘
                  │
   ┌──────────────┼──────────────────┐
   │              │                  │
┌──▼────────┐ ┌───▼──────┐ ┌─────────▼─────────┐
│ Embedder  │ │ Retriever│ │ OpenAIGenerator   │
│ (local)   │ │  (Chroma)│ │ → LM Studio       │
└───────────┘ └──────────┘ └───────────────────┘
```

Indexing runs separately (`ingest.py`) so it's a one-shot cost when docs change.

## Setup

### 1. Install LM Studio and load a model

1. Download from [lmstudio.ai](https://lmstudio.ai).
2. In LM Studio, search and download a model. Good starter choices:
   - `meta-llama-3.1-8b-instruct` (matches the job posting)
   - `mistral-7b-instruct-v0.3`
3. Open the **Developer** tab (or **Local Server** in older versions).
4. Load your model.
5. Click **Start Server**. Note the base URL (default: `http://localhost:1234/v1`).
6. Watch the server log — it shows the exact `model` identifier you'll send in requests.

### 2. Python environment

```bash
cd rag-app
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` if your LM Studio is on a different port or you want a different model name.

### 3. Add documents and index them

Drop `.pdf`, `.txt`, or `.md` files into `./docs/`, then:

```bash
python ingest.py
```

First run downloads the embedding model (~80MB) and builds the Chroma index. Subsequent runs only re-embed new docs.

### 4. Run the server

```bash
python server.py
```

Open http://localhost:8000 and ask away.

## Configuration

All knobs live in `.env`. The interesting ones:

| Variable | Default | Notes |
|---|---|---|
| `LMSTUDIO_MODEL` | `local-model` | Match what LM Studio shows in its server log |
| `EMBED_MODEL` | `all-MiniLM-L6-v2` | Try `BAAI/bge-small-en-v1.5` for better quality |
| `CHUNK_SIZE` | `220` | Words per chunk. Bigger = more context per chunk, fewer chunks total |
| `CHUNK_OVERLAP` | `40` | Helps answers that span boundaries |
| `TOP_K` | `5` | How many chunks to retrieve per query |
| `TEMPERATURE` | `0.2` | Lower = more factual, higher = more creative |

## File tour

```
rag-app/
├── config.py              # Env-driven configuration
├── ingest.py              # CLI to index documents
├── server.py              # FastAPI app
├── rag/
│   ├── store.py           # Chroma store factory
│   └── pipelines.py       # The two Haystack pipelines (the core of the app)
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── docs/                  # Drop your PDFs / MDs / TXTs here
├── chroma_store/          # Auto-created vector DB (gitignore this)
├── requirements.txt
├── .env.example
└── README.md
```

Read `rag/pipelines.py` first — it's the heart of the app and shows how Haystack's component graph works.

## API

### `POST /api/ask`

```json
{ "question": "What does the policy say about deductibles?" }
```

Response:

```json
{
  "answer": "The policy states that deductibles are...",
  "sources": [
    { "file": "policy.pdf", "snippet": "Section 4.2 — Deductibles...", "score": 0.81 }
  ]
}
```

### `GET /api/health`

Simple liveness check used by the UI.

## Calling this from .NET

The whole point of structuring it as an HTTP service is that any client can use it. From C#:

```csharp
using var client = new HttpClient();
var payload = new { question = "What does the policy say about deductibles?" };
var res = await client.PostAsJsonAsync("http://localhost:8000/api/ask", payload);
var result = await res.Content.ReadFromJsonAsync<AskResponse>();
Console.WriteLine(result.Answer);
```

This is the Python-microservice-behind-.NET pattern that the Milliman job is hinting at.

## Where to take it next

In rough order of payoff:

1. **Streaming responses** — `OpenAIGenerator` takes a `streaming_callback`. Pipe tokens through a queue into a FastAPI `StreamingResponse` (SSE) and show them in the UI as they arrive.
2. **Reranking** — add `TransformersSimilarityRanker` between the retriever and the prompt builder. Pulls retrieved chunks of mixed quality up or down by re-scoring against the query with a cross-encoder. Cheap quality win.
3. **Hybrid retrieval** — combine BM25 (keyword) and embedding retrieval, then `DocumentJoiner` with reciprocal-rank fusion. Catches answers where the exact wording matters.
4. **Conversation history** — switch `OpenAIGenerator` for `OpenAIChatGenerator` and pass prior messages so follow-up questions ("and what about clause 3?") work.
5. **Production storage** — swap `ChromaDocumentStore` for `QdrantDocumentStore` or `WeaviateDocumentStore` for real multi-user scale. The pipeline code doesn't change, just the import.
6. **Evaluation** — Haystack ships `ContextRelevanceEvaluator`, `FaithfulnessEvaluator`, `SASEvaluator`. Build a small set of question/answer pairs and run them on every change to catch regressions.

## Troubleshooting

**`Connection refused` to LM Studio**: server isn't running. In LM Studio, click "Start Server" in the Developer tab.

**`Model not found`**: the `LMSTUDIO_MODEL` env var doesn't match what LM Studio expects. Check the LM Studio server log — it prints the model identifier each request. Most LM Studio builds also accept any string while a model is loaded.

**Slow first query**: the embedding model downloads on first use (~80MB) and `sentence-transformers` warms up on first call. After that it's fast.

**Bad answers**: try (a) larger `TOP_K`, (b) larger `CHUNK_SIZE`, (c) a better embedding model like `BAAI/bge-small-en-v1.5`, (d) a larger LLM in LM Studio (8B → 70B if your machine can handle it), (e) print the retrieved chunks before generation to debug whether retrieval is the bottleneck.
