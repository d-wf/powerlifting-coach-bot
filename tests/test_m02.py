from pathlib import Path

from src.rag_chunking import chunk_documents
from src.rag_coach import build_rag_context
from src.rag_index import DEFAULT_CHROMA_DIR, DEFAULT_COLLECTION_NAME, build_chroma_index
from src.rag_retriever import retrieve_chunks


def test_chunking_preserves_metadata():
    sample_pages = [
        {
            "text": "Agachamento e supino exigem controle de volume e RPE. " * 25,
            "metadata": {
                "source_file": "guia_teste.pdf",
                "relative_path": "teste/guia_teste.pdf",
                "folder": "teste",
                "page": 3,
            },
        }
    ]
    chunks = chunk_documents(sample_pages, chunk_size=200, chunk_overlap=40)
    assert len(chunks) > 1
    assert all(c["metadata"]["source_file"] == "guia_teste.pdf" for c in chunks)
    assert all(c["metadata"]["page"] == 3 for c in chunks)
    assert all(c["metadata"]["folder"] == "teste" for c in chunks)


def test_build_rag_context_formats_sources():
    hits = [
        {
            "text": "Trecho técnico sobre progressão de volume.",
            "metadata": {"source_file": "livro.pdf", "page": 12},
            "distance": 0.25,
        }
    ]
    ctx = build_rag_context(hits)
    assert "[Fonte 1: livro.pdf, p. 12]" in ctx
    assert "Trecho técnico sobre progressão de volume." in ctx


def test_chroma_index_and_retrieve_when_present():
    chroma_dir = Path(DEFAULT_CHROMA_DIR)
    if not chroma_dir.exists():
        sample_chunks = [
            {
                "text": "Deadlift fatigue management and squat volume progression.",
                "metadata": {
                    "source_file": "sample.pdf",
                    "relative_path": "sample.pdf",
                    "folder": "root",
                    "page": 1,
                    "chunk_index": 0,
                    "total_chunks_in_page": 1,
                },
            }
        ]
        count = build_chroma_index(sample_chunks, persist_dir=chroma_dir, collection_name=DEFAULT_COLLECTION_NAME)
        assert count == 1

    hits = retrieve_chunks("squat volume", top_k=2, persist_dir=chroma_dir, collection_name=DEFAULT_COLLECTION_NAME)
    assert len(hits) >= 1
    assert "text" in hits[0] and "metadata" in hits[0]
