import json
import logging
import os
import time
from typing import Any

from dotenv import load_dotenv

load_dotenv()

from src.coach_tools import estimate_1rm, search_training_docs, working_weight_from_1rm

logger = logging.getLogger("powerlifting_coach.agent")


def _log_structured(level: int, event: str, **fields: Any) -> None:
    payload = {"event": event, **fields}
    logger.log(level, json.dumps(payload, ensure_ascii=False))

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "estimate_1rm",
            "description": "Estima 1RM a partir de carga em kg e repetições realizadas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "weight_kg": {"type": "number", "description": "Carga levantada em kg."},
                    "reps": {"type": "integer", "description": "Número de repetições (>= 1)."},
                },
                "required": ["weight_kg", "reps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "working_weight_from_1rm",
            "description": "Calcula carga de treino em kg a partir do 1RM e percentual de intensidade.",
            "parameters": {
                "type": "object",
                "properties": {
                    "one_rm_kg": {"type": "number", "description": "1RM de referência em kg."},
                    "intensity_pct": {"type": "number", "description": "Percentual de 1RM (0 a 100)."},
                },
                "required": ["one_rm_kg", "intensity_pct"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_training_docs",
            "description": "Busca trechos técnicos nos PDFs locais de powerlifting indexados no Chroma.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Termos de busca para o índice."},
                    "top_k": {"type": "integer", "description": "Quantidade de trechos (padrão 3)."},
                    "folder": {"type": "string", "description": "Filtro opcional por subpasta."},
                },
                "required": ["query"],
            },
        },
    },
]

TOOL_REGISTRY = {
    "estimate_1rm": estimate_1rm,
    "working_weight_from_1rm": working_weight_from_1rm,
    "search_training_docs": search_training_docs,
}


def _build_openai_client():
    api_key = os.getenv("AZURE_OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION") or "2024-12-01-preview"

    if not api_key:
        raise RuntimeError("Nenhuma API key encontrada em AZURE_OPENAI_API_KEY ou OPENAI_API_KEY.")

    if endpoint:
        from openai import AzureOpenAI

        return AzureOpenAI(api_key=api_key, azure_endpoint=endpoint, api_version=api_version)

    from openai import OpenAI

    return OpenAI(api_key=api_key)


def _get_model_name() -> str:
    return (
        os.getenv("AZURE_OPENAI_DEPLOYMENT")
        or os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT")
        or os.getenv("OPENAI_MODEL")
        or "gpt-4.1-mini"
    )


SYSTEM_PROMPT = (
    "És um treinador de powerlifting (agachamento, supino e levantamento terra). "
    "Usa as ferramentas disponíveis sempre que precisares calcular 1RM/cargas ou consultar "
    "a base documental de treino. Quando usares dados de documentos, cita arquivo e página."
)

_SESSION_STORE: dict[str, list[dict[str, Any]]] = {}


def get_session_history(session_id: str) -> list[dict[str, Any]]:
    """Retorna uma cópia do histórico em memória de uma sessão."""
    return list(_SESSION_STORE.get(session_id, []))


def clear_session_history(session_id: str) -> None:
    """Remove o histórico em memória de uma sessão."""
    _SESSION_STORE.pop(session_id, None)


def run_coach_agent(
    prompt: str,
    max_steps: int = 5,
    history: list[dict[str, Any]] | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    client = _build_openai_client()
    model = _get_model_name()

    if history is not None:
        prior_turns = [
            {"role": m["role"], "content": m["content"]}
            for m in history
            if m.get("role") in {"user", "assistant"} and m.get("content")
        ]
    elif session_id is not None:
        prior_turns = get_session_history(session_id)
    else:
        prior_turns = []

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *prior_turns,
        {"role": "user", "content": prompt},
    ]

    executed_tools: list[str] = []
    start_time = time.perf_counter()

    for step in range(1, max_steps + 1):
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
        )
        msg = resp.choices[0].message
        tool_calls = getattr(msg, "tool_calls", None) or []

        assistant_entry: dict[str, Any] = {
            "role": "assistant",
            "content": msg.content or "",
        }
        if tool_calls:
            assistant_entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in tool_calls
            ]
        messages.append(assistant_entry)

        if not tool_calls:
            answer = msg.content or ""
            if session_id is not None:
                _SESSION_STORE[session_id] = [
                    *prior_turns,
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": answer},
                ]
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
            _log_structured(
                logging.INFO,
                "agent_completed",
                session_id=session_id,
                steps=step,
                tools_used=executed_tools,
                latency_ms=latency_ms,
            )
            return {
                "answer": answer,
                "tools_used": executed_tools,
                "session_id": session_id,
            }

        for tc in tool_calls:
            fn_name = tc.function.name
            raw_args = tc.function.arguments or "{}"
            args = json.loads(raw_args)
            executed_tools.append(fn_name)

            fn = TOOL_REGISTRY.get(fn_name)
            try:
                result = fn(**args) if fn else {"error": f"Ferramenta desconhecida: {fn_name}"}
            except Exception as exc:
                result = {"error": str(exc)}
                _log_structured(
                    logging.ERROR,
                    "tool_execution_error",
                    tool_name=fn_name,
                    session_id=session_id,
                    error=str(exc),
                )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    fallback_answer = "Limite de passos do agente atingido sem resposta final."
    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
    _log_structured(
        logging.WARNING,
        "agent_max_steps_reached",
        session_id=session_id,
        max_steps=max_steps,
        tools_used=executed_tools,
        latency_ms=latency_ms,
    )
    if session_id is not None:
        _SESSION_STORE[session_id] = [
            *prior_turns,
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": fallback_answer},
        ]
    return {
        "answer": fallback_answer,
        "tools_used": executed_tools,
        "session_id": session_id,
    }


def main() -> None:
    query = (
        "Se fiz 160 kg para 5 reps no supino, qual meu 1RM estimado e qual carga usar a 85%? "
        "Busca também nos documentos algo sobre bench press peaking."
    )
    out = run_coach_agent(query)
    print("FERRAMENTAS USADAS:", out["tools_used"])
    print("\nRESPOSTA:\n")
    print(out["answer"])


if __name__ == "__main__":
    main()
