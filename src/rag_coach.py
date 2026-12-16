import os
from pathlib import Path
from typing import Any

import src.client as client_mod
from src.rag_index import DEFAULT_CHROMA_DIR, DEFAULT_COLLECTION_NAME
from src.rag_retriever import retrieve_chunks


def _extract_text(raw_output: Any) -> str:
    if isinstance(raw_output, tuple) and raw_output:
        raw_output = raw_output[0]
    if isinstance(raw_output, dict):
        return str(raw_output.get("content") or raw_output.get("text") or raw_output)
    for attr in ("content", "text"):
        val = getattr(raw_output, attr, None)
        if isinstance(val, str):
            return val
    return str(raw_output)


def _generate_completion(messages: list[dict[str, str]]) -> str:
    for name in ("chat", "ask", "complete", "generate_reply", "run_chat"):
        fn = getattr(client_mod, name, None)
        if callable(fn):
            return _extract_text(fn(messages))

    for attr_name in dir(client_mod):
        if attr_name.startswith("_"):
            continue
        obj = getattr(client_mod, attr_name)
        if isinstance(obj, type):
            try:
                inst = obj()
            except Exception:
                continue
            for method_name in ("chat", "ask", "complete", "send_message"):
                method = getattr(inst, method_name, None)
                if callable(method):
                    return _extract_text(method(messages))

    api_key = os.getenv("AZURE_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    deployment = (
        os.getenv("AZURE_OPENAI_DEPLOYMENT")
        or os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT")
        or os.getenv("OPENAI_MODEL")
        or "gpt-4.1-mini"
    )
    api_version = os.getenv("AZURE_OPENAI_API_VERSION") or "2024-12-01-preview"

    if not api_key:
        raise RuntimeError("Nenhuma função/classe de chat encontrada em 'src.client' e nenhuma API key configurada.")

    if endpoint:
        from openai import AzureOpenAI

        client = AzureOpenAI(api_key=api_key, azure_endpoint=endpoint, api_version=api_version)
    else:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)

    resp = client.chat.completions.create(model=deployment, messages=messages)
    return resp.choices[0].message.content or ""


def build_rag_context(hits: list[dict[str, Any]]) -> str:
    if not hits:
        return "Nenhum trecho relevante encontrado na base local."

    blocks: list[str] = []
    for idx, hit in enumerate(hits, start=1):
        meta = hit.get("metadata") or {}
        source = meta.get("source_file", "desconhecido")
        page = meta.get("page", "?")
        text = (hit.get("text") or "").strip()
        blocks.append(f"[Fonte {idx}: {source}, p. {page}]\n{text}")

    return "\n\n---\n\n".join(blocks)


def answer_with_rag(
    question: str,
    top_k: int = 4,
    folder: str | None = None,
    persist_dir: Path = DEFAULT_CHROMA_DIR,
    collection_name: str = DEFAULT_COLLECTION_NAME,
) -> dict[str, Any]:
    hits = retrieve_chunks(
        query=question,
        top_k=top_k,
        folder=folder,
        persist_dir=persist_dir,
        collection_name=collection_name,
    )
    context_str = build_rag_context(hits)

    system_prompt = (
        "És um treinador especializado em powerlifting (agachamento, supino e levantamento terra). "
        "Responde de forma técnica, direta e objetiva, priorizando estritamente os trechos fornecidos "
        "no CONTEXTO RECUPERADO. Sempre que usares informação de um trecho, cita a referência exata "
        "no formato [Fonte X: nome_do_arquivo.pdf, p. Y]. Se o contexto não contiver resposta "
        "suficiente para um ponto específico, indica isso claramente em vez de inventar."
    )

    user_prompt = (
        f"PERGUNTA:\n{question}\n\n"
        f"CONTEXTO RECUPERADO:\n{context_str}"
    )

    answer_text = _generate_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    )

    return {
        "question": question,
        "answer": answer_text,
        "sources": [
            {
                "ref": f"Fonte {i}",
                "source_file": (h.get("metadata") or {}).get("source_file"),
                "page": (h.get("metadata") or {}).get("page"),
                "folder": (h.get("metadata") or {}).get("folder"),
                "distance": h.get("distance"),
            }
            for i, h in enumerate(hits, start=1)
        ],
    }


def main() -> None:
    question = "squat bench progression volume fatigue management"
    out = answer_with_rag(question, top_k=4)
    print("PERGUNTA:", out["question"])
    print("\nRESPOSTA:\n")
    print(out["answer"])
    print("\nFONTES CONSULTADAS:")
    for s in out["sources"]:
        print(f"  - {s['ref']}: {s['source_file']} (p. {s['page']}, dist={s['distance']:.4f})")


if __name__ == "__main__":
    main()
