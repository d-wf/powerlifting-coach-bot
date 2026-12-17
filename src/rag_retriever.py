from pathlib import Path
from typing import Any

import chromadb

from src.rag_index import (
    DEFAULT_CHROMA_DIR,
    DEFAULT_COLLECTION_NAME,
    DEFAULT_EMBEDDING_DEPLOYMENT,
    AzureEmbeddingFunction,
)


def retrieve_chunks(
    query: str,
    top_k: int = 4,
    folder: str | None = None,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION_NAME,
    embedding_deployment: str = DEFAULT_EMBEDDING_DEPLOYMENT,
) -> list[dict[str, Any]]:
    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = AzureEmbeddingFunction(deployment=embedding_deployment)
    collection = client.get_collection(name=collection_name, embedding_function=ef)

    where_filter = {"folder": folder} if folder else None
    result = collection.query(
        query_texts=[query],
        n_results=top_k,
        where=where_filter,
    )

    docs = (result.get("documents") or [[]])[0]
    metas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    ids = (result.get("ids") or [[]])[0]

    items: list[dict[str, Any]] = []
    for doc_id, text, meta, dist in zip(ids, docs, metas, distances):
        items.append(
            {
                "id": doc_id,
                "text": text,
                "metadata": meta,
                "distance": dist,
            }
        )
    return items


def main() -> None:
    sample_queries = [
        "progressao de volume e gestao de fadiga no agachamento e supino",
        "bench press peaking taper",
        "deadlift fatigue management",
    ]

    for q in sample_queries:
        print("=" * 80)
        print(f"QUERY: {q}")
        hits = retrieve_chunks(q, top_k=3)
        for rank, hit in enumerate(hits, start=1):
            meta = hit["metadata"]
            snippet = hit["text"].replace("\n", " ")[:220]
            print(
                f"  #{rank} | dist={hit['distance']:.4f} | "
                f"{meta.get('source_file')} (p.{meta.get('page')}, folder={meta.get('folder')})"
            )
            print(f"       {snippet}")


if __name__ == "__main__":
    main()
