import os
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from dotenv import load_dotenv
from openai import AzureOpenAI

from src.rag_chunking import chunk_documents
from src.rag_ingest import extract_pdf_pages

load_dotenv()

DEFAULT_CHROMA_DIR = Path("data") / "chroma"
DEFAULT_COLLECTION_NAME = "powerlifting_docs"
BATCH_SIZE = 100
DEFAULT_EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT") or "text-embedding-3-small"


class AzureEmbeddingFunction(EmbeddingFunction[Documents]):
    def __init__(self, deployment: str = DEFAULT_EMBEDDING_DEPLOYMENT) -> None:
        api_key = os.getenv("AZURE_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION") or "2024-12-01-preview"

        if not api_key or not endpoint:
            raise RuntimeError("Configure AZURE_OPENAI_API_KEY e AZURE_OPENAI_ENDPOINT no .env ou ambiente.")

        self.deployment = deployment
        self._client = AzureOpenAI(
            api_key=api_key,
            azure_endpoint=endpoint,
            api_version=api_version,
        )

    def name(self) -> str:
        return f"azure-{self.deployment}"

    def __call__(self, input: Documents) -> Embeddings:
        texts = [t if t.strip() else " " for t in input]
        resp = self._client.embeddings.create(
            model=self.deployment,
            input=texts,
        )
        ordered = sorted(resp.data, key=lambda item: item.index)
        return [item.embedding for item in ordered]


def build_chroma_index(
    chunks: list[dict[str, Any]],
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    batch_size: int = BATCH_SIZE,
    reset: bool = True,
    embedding_deployment: str = DEFAULT_EMBEDDING_DEPLOYMENT,
) -> int:
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = AzureEmbeddingFunction(deployment=embedding_deployment)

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
