from pydantic import BaseModel, Field


class PrescricaoExercicio(BaseModel):
    exercicio: str = Field(..., description="Nome do levantamento ou variação, ex.: Agachamento com pausa")
    series: int = Field(..., ge=1, le=12, description="Número de séries de trabalho")
    repeticoes: str = Field(..., description="Faixa ou número de repetições, ex.: 3-5 ou 1-3")
    rpe_alvo: float = Field(..., ge=5.0, le=10.0, description="RPE alvo na escala de 5 a 10")
    descanso_seg: int = Field(..., ge=30, le=600, description="Descanso recomendado em segundos")


class PlanoSessaoPowerlifting(BaseModel):
    foco_sessao: str = Field(..., description="Objetivo principal da sessão, ex.: Técnica e potência no supino")
    estimativa_duracao_min: int = Field(..., ge=15, le=240)
    prescricoes: list[PrescricaoExercicio] = Field(..., min_length=1)
    observacoes_seguranca: list[str] = Field(default_factory=list)
