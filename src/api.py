import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config.settings import settings
from src.coach_agent import (
    add_weekly_feedback,
    check_and_consume_rate_limit,
    get_athlete_profile,
    get_weekly_feedbacks,
    run_coach_agent,
    save_athlete_profile,
)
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
    questions_used: int | None = None
    questions_limit: int | None = None
    session_closed: bool = False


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


class AthleteProfile(BaseModel):
    name: str = Field(..., min_length=1, description="Nome do atleta.")
    sex: Literal["masculino", "feminino"] = Field(..., description="Sexo biológico do atleta.")
    age: int = Field(..., ge=12, le=100, description="Idade do atleta em anos.")
    height_cm: float = Field(..., ge=100, le=250, description="Altura do atleta em cm.")
    bodyweight_kg: float = Field(..., gt=20, le=300, description="Peso corporal em kg.")
    training_experience: Literal["menos_1_ano", "1_a_3_anos", "3_a_6_anos", "mais_6_anos"] = Field(
        ..., description="Tempo de treino no powerlifting/força."
    )
    squat_1rm_kg: float = Field(..., gt=0, le=9999, description="1RM atual do agachamento em kg.")
    bench_1rm_kg: float = Field(..., gt=0, le=9999, description="1RM atual do supino em kg.")
    deadlift_1rm_kg: float = Field(..., gt=0, le=9999, description="1RM atual do levantamento terra em kg.")
    goals: list[str] = Field(..., min_length=1, description="Objetivos específicos selecionados.")
    competition_date: str | None = Field(
        default=None, description="Data da próxima competição no formato YYYY-MM-DD (opcional)."
    )
    training_days: list[str] = Field(..., min_length=1, description="Dias da semana selecionados para treino.")
    sleep_hours: float = Field(..., ge=3, le=14, description="Média de horas de sono por noite.")
    recovery_capacity: Literal["baixa", "moderada", "alta"] = Field(
        ..., description="Capacidade de recuperação e adaptação ao treino."
    )
    injury_history: str = Field(default="", description="Histórico de lesões ou limitações físicas.")
    equipment_and_restrictions: str = Field(
        default="", description="Equipamentos disponíveis e restrições médicas."
    )


class ProfileResponse(BaseModel):
    session_id: str
    profile: AthleteProfile | None = None


class WeeklyFeedback(BaseModel):
    week_label: str = Field(..., min_length=1, description="Identificação da semana/bloco (ex.: Bloco 1 - Semanas 1-4).")
    fatigue_level: Literal["baixa", "moderada", "alta"] = Field(..., description="Nível de fadiga percebida.")
    completed_as_planned: bool = Field(..., description="Se conseguiu cumprir séries e cargas planejadas.")
    joint_pain: str = Field(default="", description="Dores articulares ou desconfortos observados.")
    notes: str = Field(default="", description="Observações adicionais do atleta.")


class FeedbackListResponse(BaseModel):
    session_id: str
    feedbacks: list[WeeklyFeedback]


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


@app.get("/profile/{session_id}", response_model=ProfileResponse, tags=["Perfil"])
def read_profile(session_id: str) -> ProfileResponse:
    """Retorna o perfil do atleta salvo para a sessão informada."""
    stored = get_athlete_profile(session_id)
    return ProfileResponse(
        session_id=session_id,
        profile=AthleteProfile(**stored) if stored else None,
    )


@app.put("/profile/{session_id}", response_model=ProfileResponse, tags=["Perfil"])
def upsert_profile(session_id: str, payload: AthleteProfile) -> ProfileResponse:
    """Salva ou atualiza os 10 dados essenciais do perfil do atleta na sessão."""
    saved = save_athlete_profile(session_id, payload.model_dump())
    return ProfileResponse(
        session_id=session_id,
        profile=AthleteProfile(**saved),
    )


@app.get("/feedback/{session_id}", response_model=FeedbackListResponse, tags=["Perfil"])
def list_feedbacks(session_id: str) -> FeedbackListResponse:
    """Lista os feedbacks semanais registrados para a sessão."""
    items = get_weekly_feedbacks(session_id)
    return FeedbackListResponse(
        session_id=session_id,
        feedbacks=[WeeklyFeedback(**item) for item in items],
    )


@app.post("/feedback/{session_id}", response_model=FeedbackListResponse, tags=["Perfil"])
def create_feedback(session_id: str, payload: WeeklyFeedback) -> FeedbackListResponse:
    """Registra o feedback semanal da planilha atual para liberar e calibrar as próximas semanas."""
    items = add_weekly_feedback(session_id, payload.model_dump())
    return FeedbackListResponse(
        session_id=session_id,
        feedbacks=[WeeklyFeedback(**item) for item in items],
    )


_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    _ASSETS_DIR = _FRONTEND_DIST / "assets"
    if _ASSETS_DIR.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")

    @app.get("/", include_in_schema=False)
    @app.get("/app", include_in_schema=False)
    @app.get("/app/", include_in_schema=False)
    def serve_frontend_index():
        return FileResponse(str(_FRONTEND_DIST / "index.html"))

    @app.get("/logo.png", include_in_schema=False)
    def serve_frontend_logo():
        return FileResponse(str(_FRONTEND_DIST / "logo.png"))

    @app.get("/favicon.svg", include_in_schema=False)
    def serve_frontend_favicon():
        return FileResponse(str(_FRONTEND_DIST / "favicon.svg"))


@app.post("/ask", response_model=AskResponse, tags=["Coach"])
def ask_coach(payload: AskRequest) -> AskResponse:
    """Envia uma pergunta ao agente de powerlifting com tool calling e suporte a contexto."""
    start_time = time.perf_counter()
    rate_key = payload.session_id or "global"
    allowed, retry_after, used_count, max_questions = check_and_consume_rate_limit(rate_key)
    if not allowed:
        hours = retry_after // 3600
        minutes = (retry_after % 3600) // 60
        raise HTTPException(
            status_code=429,
            detail=(
                f"Limite de perguntas desta sessão atingido ({used_count}/{max_questions}). "
                f"Novas perguntas serão liberadas em {hours}h {minutes}min (após 24h)."
            ),
        )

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
        questions_used=used_count,
        questions_limit=max_questions,
        session_closed=used_count >= max_questions,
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
