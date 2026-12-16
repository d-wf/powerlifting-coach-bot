from pathlib import Path
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.rag_ingest import extract_pdf_pages

DEFAULT_CHUNK_SIZE = 900
DEFAULT_CHUNK_OVERLAP = 150


def chunk_documents(
    pages: list[dict[str, Any]],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[dict[str, Any]] = []

    for page_doc in pages:
        text = page_doc["text"]
        base_meta = page_doc["metadata"]
        splits = splitter.split_text(text)

        for idx, split_text in enumerate(splits):
            cleaned = split_text.strip()
            if not cleaned:
                continue

            chunks.append(
                {
                    "text": cleaned,
                    "metadata": {
                        **base_meta,
                        "chunk_index": idx,
                        "total_chunks_in_page": len(splits),
                    },
                }
            )

    return chunks


def main() -> None:
    raw_dir = Path("data") / "raw"
    pages = extract_pdf_pages(raw_dir, use_fallback=False)
    chunks = chunk_documents(pages)

    avg_len = (
        sum(len(c["text"]) for c in chunks) / len(chunks)
        if chunks
        else 0.0
    )
    print(f"Total de chunks gerados: {len(chunks)} | Tamanho médio (chars): {avg_len:.1f}")

    if chunks:
        sample = chunks[0]
        print("Amostra metadados:", sample["metadata"])
        print("Amostra chunk (250 chars):", sample["text"][:250].replace("\n", " "))


if __name__ == "__main__":
    main()
