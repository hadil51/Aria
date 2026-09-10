import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.rag.retriever import ingest_directory


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documents into ChromaDB")
    parser.add_argument("--source", default=None, help="Source directory of documents")
    parser.add_argument("--no-reset", action="store_true", help="Append without clearing collection")
    args = parser.parse_args()
    result = ingest_directory(source_dir=args.source, reset=not args.no_reset)
    print(f"Ingested {result['chunks']} chunks from {result['sources']} sources")


if __name__ == "__main__":
    main()
