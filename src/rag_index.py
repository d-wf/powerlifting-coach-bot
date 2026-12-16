import hashlib
import math
import re
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from src.rag_chunking import chunk_documents
from src.rag_ingest import extract_pdf_pages

DEFAULT_CHROMA_DIR = Path("data") / "chroma"
DEFAULT_COLLECTION_NAME = "powerlifting_docs"
BATCH_SIZE = 250
EMBED_DIM = 384


class LocalHashEmbeddingFunction(EmbeddingFunction[Documents]):
    def __init__(self, dim: int = EMBED_DIM) -> None:
        self.dim = dim

    def _embed_text(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9_]+", text.lower())
        if not tokens:
            return vec

        for tok in tokens:
            h = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(h[:4], "little") % self.dim
            sign = 1.0 if (h[4] & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0.0:
            vec = [x / norm for x in vec]
        return vec

    def __call__(self, input: Documents) -> Embeddings:
        return [self._embed_text(doc) for doc in input]


def build_chroma_index(
    chunks: list[dict[str, Any]],
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    batch_size: int = BATCH_SIZE,
    reset: bool = True,
) -> int:
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = LocalHashEmbeddingFunction(dim=EMBED_DIM)

    if reset:
        existing = [c.name for c in client.list_collections()]
        if collection_name in existing:
            client.delete_collection(name=collection_name)

    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )

    total_indexed = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        ids = [
            f"{c['metadata']['relative_path']}::p{c['metadata']['page']}::c{c['metadata']['chunk_index']}::{start + i}"
            for i, c in enumerate(batch)
        ]
        documents = [c["text"] for c in batch]
        metadatas = [c["metadata"] for c in batch]

        collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
        )
        total_indexed += len(batch)
        print(f"Indexados {total_indexed}/{len(chunks)} chunks...")

    return total_indexed


def main() -> None:
    raw_dir = Path("data") / "raw"
    pages = extract_pdf_pages(raw_dir, use_fallback=False)
    chunks = chunk_documents(pages)
    total = build_chroma_index(chunks)
    print(f"Concluído. Total na coleção '{DEFAULT_COLLECTION_NAME}': {total} chunks em '{DEFAULT_CHROMA_DIR}'.")


if __name__ == "__main__":
    main()
