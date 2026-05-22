"""CLI to ingest documents into the vector store.

Usage:
    python ingest.py              # ingest everything in ./docs
    python ingest.py path/to/dir  # ingest a specific dir
    python ingest.py file.pdf     # ingest a single file
"""
import argparse
from pathlib import Path

from config import DOCS_DIR
from rag.pipelines import build_indexing_pipeline


SUPPORTED = {".pdf", ".txt", ".md"}


def collect_files(target: Path) -> list[Path]:
    if target.is_dir():
        return [
            p for p in target.rglob("*")
            if p.is_file() and p.suffix.lower() in SUPPORTED
        ]
    if target.is_file() and target.suffix.lower() in SUPPORTED:
        return [target]
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documents into the RAG store.")
    parser.add_argument(
        "path",
        nargs="?",
        default=str(DOCS_DIR),
        help=f"File or directory to ingest (default: {DOCS_DIR})",
    )
    args = parser.parse_args()

    target = Path(args.path).expanduser().resolve()
    if not target.exists():
        print(f"❌ Path not found: {target}")
        return

    files = collect_files(target)
    if not files:
        print(f"❌ No supported files (.pdf, .txt, .md) found in {target}")
        return

    print(f"📄 Found {len(files)} file(s) under {target}:")
    for f in files:
        print(f"   · {f.relative_to(target.parent if target.is_file() else target)}")

    print("\n⚙️  Building indexing pipeline...")
    pipe = build_indexing_pipeline()

    print("🚚 Indexing (first run downloads the embedding model)...")
    pipe.run({"router": {"sources": files}})
    print("✅ Done. You can now run: python server.py")


if __name__ == "__main__":
    main()
