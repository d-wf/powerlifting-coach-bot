from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.coach_agent import run_coach_agent
from src.coach_tools import estimate_1rm, working_weight_from_1rm

app = FastAPI(
    title="Powerlifting Coach Bot API",
    description=(
        "API para o assistente especializado em powerlifting com RAG local, "
        "tool calling e cálculos determinísticos de 1RM e cargas de treino."
    ),
    version="0.4.0",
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


@app.get("/health", response_model=HealthResponse, tags=["Operação"])
def health() -> HealthResponse:
    """Verifica se a API está ativa."""
    return HealthResponse(status="ok")


@app.post("/ask", response_model=AskResponse, tags=["Coach"])
def ask_coach(payload: AskRequest) -> AskResponse:
    """Envia uma pergunta ao agente de powerlifting com tool calling e suporte a contexto."""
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
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return AskResponse(
        answer=result.get("answer", ""),
        tools_used=result.get("tools_used", []),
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
