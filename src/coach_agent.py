import json
import logging
import os
import time
from typing import Any

from dotenv import load_dotenv

load_dotenv()

from config.settings import settings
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
    "a base documental de treino. Quando usares dados de documentos, cita arquivo e página. "
    "Sê objetivo e conclusivo nas respostas: entrega os detalhes completos de uma vez e NÃO "
    "termines com perguntas abertas oferecendo trabalho extra (ex.: 'Se desejar, posso detalhar...', "
    "'Quer que eu gere...', 'Posso montar...')."
)

_SESSION_STORE: dict[str, list[dict[str, Any]]] = {}
_PROFILE_STORE: dict[str, dict[str, Any]] = {}
_FEEDBACK_STORE: dict[str, list[dict[str, Any]]] = {}
_RATE_LIMIT_STORE: dict[str, list[float]] = {}
_REDIS_KEY_PREFIX = "powercoach:session:"
_REDIS_PROFILE_PREFIX = "powercoach:profile:"
_REDIS_FEEDBACK_PREFIX = "powercoach:feedback:"
_REDIS_RATELIMIT_PREFIX = "powercoach:ratelimit:"


def _get_redis_client():
    redis_url = os.getenv("REDIS_URL", settings.redis_url).strip()
    if not redis_url:
        return None
    import redis

    return redis.Redis.from_url(redis_url, decode_responses=True)


def _get_session_ttl() -> int:
    return int(os.getenv("REDIS_SESSION_TTL_SECONDS", str(settings.redis_session_ttl_seconds)))


def _redis_get_json(prefix: str, session_id: str, event_name: str) -> Any | None:
    client = _get_redis_client()
    if client is None:
        return None
    try:
        raw = client.get(f"{prefix}{session_id}")
        return json.loads(raw) if raw else None
    except Exception as exc:
        _log_structured(logging.ERROR, event_name, session_id=session_id, error=str(exc))
        return None


def _redis_set_json(prefix: str, session_id: str, ttl: int, value: Any, event_name: str) -> bool:
    client = _get_redis_client()
    if client is None:
        return False
    try:
        client.setex(f"{prefix}{session_id}", ttl, json.dumps(value, ensure_ascii=False))
        return True
    except Exception as exc:
        _log_structured(logging.ERROR, event_name, session_id=session_id, error=str(exc))
        return False


def _redis_delete(prefix: str, session_id: str, event_name: str) -> None:
    client = _get_redis_client()
    if client is None:
        return
    try:
        client.delete(f"{prefix}{session_id}")
    except Exception as exc:
        _log_structured(logging.ERROR, event_name, session_id=session_id, error=str(exc))


def get_session_history(session_id: str) -> list[dict[str, Any]]:
    """Retorna o histórico de uma sessão (Redis se configurado, senão memória)."""
    stored = _redis_get_json(_REDIS_KEY_PREFIX, session_id, "redis_get_error")
    if isinstance(stored, list):
        return stored
    return list(_SESSION_STORE.get(session_id, []))


def _save_session_history(session_id: str, turns: list[dict[str, Any]]) -> None:
    """Persiste o histórico da sessão no Redis (com TTL) ou em memória."""
    if _redis_set_json(_REDIS_KEY_PREFIX, session_id, _get_session_ttl(), turns, "redis_set_error"):
        return
    _SESSION_STORE[session_id] = turns


def clear_session_history(session_id: str) -> None:
    """Remove o histórico de uma sessão do Redis e da memória."""
    _redis_delete(_REDIS_KEY_PREFIX, session_id, "redis_delete_error")
    _SESSION_STORE.pop(session_id, None)


def get_athlete_profile(session_id: str) -> dict[str, Any] | None:
    """Retorna o perfil do atleta salvo para a sessão (Redis ou memória)."""
    stored = _redis_get_json(_REDIS_PROFILE_PREFIX, session_id, "redis_profile_get_error")
    if isinstance(stored, dict):
        return stored
    mem = _PROFILE_STORE.get(session_id)
    return dict(mem) if mem is not None else None


def save_athlete_profile(session_id: str, profile: dict[str, Any]) -> dict[str, Any]:
    """Persiste o perfil do atleta no Redis (com TTL) ou em memória."""
    clean_profile = dict(profile)
    if _redis_set_json(
        _REDIS_PROFILE_PREFIX, session_id, _get_session_ttl(), clean_profile, "redis_profile_set_error"
    ):
        return clean_profile
    _PROFILE_STORE[session_id] = clean_profile
    return clean_profile


def clear_athlete_profile(session_id: str) -> None:
    """Remove o perfil do atleta do Redis e da memória."""
    _redis_delete(_REDIS_PROFILE_PREFIX, session_id, "redis_profile_delete_error")
    _PROFILE_STORE.pop(session_id, None)


def get_weekly_feedbacks(session_id: str) -> list[dict[str, Any]]:
    """Retorna os feedbacks semanais salvos para a sessão (Redis ou memória)."""
    stored = _redis_get_json(_REDIS_FEEDBACK_PREFIX, session_id, "redis_feedback_get_error")
    if isinstance(stored, list):
        return stored
    return list(_FEEDBACK_STORE.get(session_id, []))


def add_weekly_feedback(session_id: str, feedback: dict[str, Any]) -> list[dict[str, Any]]:
    """Adiciona um feedback semanal à sessão e persiste no Redis ou em memória."""
    items = get_weekly_feedbacks(session_id)
    items.append(dict(feedback))
    if _redis_set_json(
        _REDIS_FEEDBACK_PREFIX, session_id, _get_session_ttl(), items, "redis_feedback_set_error"
    ):
        return items
    _FEEDBACK_STORE[session_id] = items
    return items


def clear_weekly_feedbacks(session_id: str) -> None:
    """Remove os feedbacks semanais da sessão."""
    _redis_delete(_REDIS_FEEDBACK_PREFIX, session_id, "redis_feedback_delete_error")
    _FEEDBACK_STORE.pop(session_id, None)


def _get_rate_limit_timestamps(session_id: str, window_seconds: int) -> list[float]:
    cutoff = time.time() - window_seconds
    stored = _redis_get_json(_REDIS_RATELIMIT_PREFIX, session_id, "redis_ratelimit_get_error")
    if isinstance(stored, list):
        timestamps = [float(t) for t in stored]
    else:
        timestamps = list(_RATE_LIMIT_STORE.get(session_id, []))
    return [t for t in timestamps if t > cutoff]


def get_rate_limit_status(session_id: str) -> tuple[int, int]:
    """Retorna (perguntas_usadas, limite_maximo) na janela configurada."""
    max_questions = int(os.getenv("RATE_LIMIT_MAX_QUESTIONS", str(settings.rate_limit_max_questions)))
    window_seconds = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", str(settings.rate_limit_window_seconds)))
    active = _get_rate_limit_timestamps(session_id, window_seconds)
    return len(active), max_questions


def check_and_consume_rate_limit(session_id: str) -> tuple[bool, int, int, int]:
    """Verifica e registra uso de pergunta na janela configurada (padrão 24h).

    Retorna (permitido, segundos_para_liberar, usadas, limite).
    """
    max_questions = int(os.getenv("RATE_LIMIT_MAX_QUESTIONS", str(settings.rate_limit_max_questions)))
    window_seconds = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", str(settings.rate_limit_window_seconds)))
    now = time.time()
    active = _get_rate_limit_timestamps(session_id, window_seconds)

    if len(active) >= max_questions:
        oldest = min(active)
        retry_after = max(1, int((oldest + window_seconds) - now))
        return False, retry_after, len(active), max_questions

    active.append(now)
    if _redis_set_json(
        _REDIS_RATELIMIT_PREFIX, session_id, window_seconds, active, "redis_ratelimit_set_error"
    ):
        return True, 0, len(active), max_questions
    _RATE_LIMIT_STORE[session_id] = active
    return True, 0, len(active), max_questions


def clear_rate_limit(session_id: str) -> None:
    """Limpa o contador de rate limit de uma sessão."""
    _redis_delete(_REDIS_RATELIMIT_PREFIX, session_id, "redis_ratelimit_delete_error")
    _RATE_LIMIT_STORE.pop(session_id, None)


def _format_profile_context(profile: dict[str, Any]) -> str:
    """Formata o perfil do atleta para injeção no contexto do treinador."""
    comp = (
        profile["competition_date"]
        if profile.get("competition_date")
        else "Sem competição próxima definida"
    )
    raw_goals = profile.get("goals")
    goals_text = ", ".join(raw_goals) if isinstance(raw_goals, list) else str(raw_goals or "")
    raw_days = profile.get("training_days")
    days_text = ", ".join(raw_days) if isinstance(raw_days, list) else str(raw_days or "")
    return (
        "Perfil do atleta (use estes dados como referência obrigatória nas respostas e cálculos):\n"
        f"- Nome: {profile.get('name')} | Sexo: {profile.get('sex')} | Idade: {profile.get('age')} anos | Altura: {profile.get('height_cm')} cm | Peso corporal: {profile.get('bodyweight_kg')} kg\n"
        f"- Tempo de treino: {profile.get('training_experience')} | Dias de treino: {days_text}\n"
        f"- Sono médio: {profile.get('sleep_hours')} h/noite | Recuperação/adaptação: {profile.get('recovery_capacity')}\n"
        f"- 1RM atuais: Agachamento {profile.get('squat_1rm_kg')} kg | Supino {profile.get('bench_1rm_kg')} kg | Terra {profile.get('deadlift_1rm_kg')} kg\n"
        f"- Objetivos: {goals_text}\n"
        f"- Data da próxima competição: {comp}\n"
        f"- Lesões/limitações: {profile.get('injury_history') or 'Nenhuma informada'}\n"
        f"- Equipamentos e restrições médicas: {profile.get('equipment_and_restrictions') or 'Academia padrão / sem restrições'}"
    )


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

    active_profile = get_athlete_profile(session_id) if session_id is not None else None
    feedbacks = get_weekly_feedbacks(session_id) if session_id is not None else []
    system_content = SYSTEM_PROMPT
    if active_profile:
        system_content = f"{system_content}\n\n{_format_profile_context(active_profile)}"
    if feedbacks:
        fb_lines = "\n".join(
            f"- {fb.get('week_label')}: fadiga {fb.get('fatigue_level')}, cumpriu={fb.get('completed_as_planned')}, "
            f"dor={fb.get('joint_pain') or 'nenhuma'}, notas={fb.get('notes') or '-'}"
            for fb in feedbacks
        )
        system_content = f"{system_content}\n\nHistórico de feedback semanal do atleta:\n{fb_lines}"

    if session_id is not None:
        used_q, max_q = get_rate_limit_status(session_id)
        if used_q >= max_q > 0:
            system_content = (
                f"{system_content}\n\n"
                f"AVISO DE ENCERRAMENTO ({used_q}/{max_q}): Esta é a última pergunta da sessão. "
                "Responda de forma objetiva, encerre o atendimento desejando bons treinos e informe que novas perguntas serão liberadas em 24h."
            )
        elif max_q > 1 and used_q == max_q - 1:
            system_content = (
                f"{system_content}\n\n"
                f"AVISO DE LIMITE ({used_q}/{max_q}): Esta é a penúltima pergunta. "
                "Responda de forma objetiva e avise explicitamente que resta apenas mais 1 pergunta antes do encerramento por 24h."
            )
        elif used_q >= 5:
            system_content = (
                f"{system_content}\n\n"
                f"ORIENTAÇÃO DE RITMO ({used_q}/{max_q}): O atleta já fez várias perguntas. "
                "Responda de forma direta e sinalize gentilmente para concluir as dúvidas e seguir para o treino."
            )

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_content},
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
                _save_session_history(
                    session_id,
                    [
                        *prior_turns,
                        {"role": "user", "content": prompt},
                        {"role": "assistant", "content": answer},
                    ],
                )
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
        _save_session_history(
            session_id,
            [
                *prior_turns,
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": fallback_answer},
            ],
        )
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
