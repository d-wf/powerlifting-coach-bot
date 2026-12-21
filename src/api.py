import json
import logging
import os
import time
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config.settings import settings
from src.coach_agent import run_coach_agent
from src.coach_tools import estimate_1rm, working_weight_from_1rm

logger = logging.getLogger("powerlifting_coach.api")


def _log_api_event(level: int, event: str, **fields: Any) -> None:
    payload = {"event": event, **fields}
    logger.log(level, json.dumps(payload, ensure_ascii=False))


app = FastAPI(
    title="Powerlifting Coach Bot API",
    description=(
        "API para o assistente especializado em powerlifting com RAG local, "
        "tool calling e cálculos determinísticos de 1RM e cargas de treino."
    ),
    version="0.4.0",
)

_raw_origins = os.getenv("CORS_ORIGINS", settings.cors_origins)
_cors_origins = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class AskRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="Pergunta ou solicitação para o coach.")
    max_steps: int = Field(default=5, ge=1, le=10, description="Máximo de iterações do loop de tool calling.")
    session_id: str | None = Field(
        default=None,
        min_length=1,
        description="Identificador opcional de sessão em memória para manter contexto entre turnos.",
    )
    history: list[ChatMessage] | None = Field(
        default=None,
        description="Histórico explícito de mensagens anteriores (sobrescreve session_id se fornecido).",
    )


class AskResponse(BaseModel):
    answer: str
    tools_used: list[str]
    session_id: str | None = None


class OneRMRequest(BaseModel):
    weight_kg: float = Field(..., gt=0, description="Carga levantada em kg.")
    reps: int = Field(..., ge=1, description="Número de repetições realizadas.")


class OneRMResponse(BaseModel):
    input_weight_kg: float
    reps: int
    average_1rm_kg: float
    formulas: dict[str, float]


class WorkingWeightRequest(BaseModel):
    one_rm_kg: float = Field(..., gt=0, description="1RM de referência em kg.")
    intensity_pct: float = Field(..., gt=0, le=100, description="Percentual de intensidade (0 < % <= 100).")


class WorkingWeightResponse(BaseModel):
    one_rm_kg: float
    intensity_pct: float
    target_weight_kg: float


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        _log_api_event(
            logging.ERROR,
            "http_request_error",
            method=request.method,
            path=request.url.path,
            latency_ms=latency_ms,
            error=str(exc),
        )
        raise

    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
    _log_api_event(
        logging.INFO,
        "http_request",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        latency_ms=latency_ms,
    )
    return response


@app.get("/health", response_model=HealthResponse, tags=["Operação"])
def health() -> HealthResponse:
    """Verifica se a API está ativa."""
    return HealthResponse(status="ok")


@app.post("/ask", response_model=AskResponse, tags=["Coach"])
def ask_coach(payload: AskRequest) -> AskResponse:
    """Envia uma pergunta ao agente de powerlifting com tool calling e suporte a contexto."""
    start_time = time.perf_counter()
    history_dicts = (
        [msg.model_dump() for msg in payload.history]
        if payload.history is not None
        else None
    )
    try:
        result = run_coach_agent(
            prompt=payload.prompt,
            max_steps=payload.max_steps,
            history=history_dicts,
            session_id=payload.session_id,
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        _log_api_event(
            logging.ERROR,
            "ask_coach_error",
            session_id=payload.session_id,
            latency_ms=latency_ms,
            error=str(exc),
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
    tools_used = result.get("tools_used", [])
    _log_api_event(
        logging.INFO,
        "ask_coach_success",
        session_id=result.get("session_id", payload.session_id),
        tools_used=tools_used,
        latency_ms=latency_ms,
    )

    return AskResponse(
        answer=result.get("answer", ""),
        tools_used=tools_used,
        session_id=result.get("session_id", payload.session_id),
    )


@app.post("/calc/1rm", response_model=OneRMResponse, tags=["Cálculos"])
def calc_1rm(payload: OneRMRequest) -> OneRMResponse:
    """Calcula a estimativa de 1RM usando múltiplas fórmulas."""
    try:
        result = estimate_1rm(weight_kg=payload.weight_kg, reps=payload.reps)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return OneRMResponse(**result)


@app.post("/calc/working-weight", response_model=WorkingWeightResponse, tags=["Cálculos"])
def calc_working_weight(payload: WorkingWeightRequest) -> WorkingWeightResponse:
    """Calcula a carga de trabalho em kg a partir do 1RM e do percentual de intensidade."""
    try:
        result = working_weight_from_1rm(
            one_rm_kg=payload.one_rm_kg,
            intensity_pct=payload.intensity_pct,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return WorkingWeightResponse(**result)
