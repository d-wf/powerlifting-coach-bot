from unittest.mock import MagicMock, patch

from config.settings import Settings
from src.cli import trim_history
from src.client import LLMClient
from src.prompt_loader import load_prompt
from src.schemas import PlanoSessaoPowerlifting


def test_load_prompt_coach_v1() -> None:
    content = load_prompt("coach_system_v1.md")
    assert "Powerlifting" in content
    assert "RPE" in content


def test_trim_history_preserves_system_and_limits_window() -> None:
    msgs = [{"role": "system", "content": "sys"}]
    for i in range(8):
        msgs.append({"role": "user", "content": f"u{i}"})
        msgs.append({"role": "assistant", "content": f"a{i}"})

    trimmed = trim_history(msgs, max_messages=6)
    assert trimmed[0] == {"role": "system", "content": "sys"}
    assert len(trimmed) == 7
    assert trimmed[1:] == msgs[-6:]


def test_plano_sessao_schema_validation() -> None:
    plano = PlanoSessaoPowerlifting(
        foco_sessao="Supino técnico",
        estimativa_duracao_min=50,
        prescricoes=[
            {
                "exercicio": "Supino com pausa",
                "series": 4,
                "repeticoes": "3-5",
                "rpe_alvo": 7.5,
                "descanso_seg": 180,
            }
        ],
        observacoes_seguranca=["Manter escápulas estáveis."],
    )
    assert plano.prescricoes[0].series == 4


def test_llm_client_chat_structured_with_mock() -> None:
    cfg = Settings(llm_provider="openai", openai_api_key="test-key", openai_model="gpt-4.1-mini")
    client = LLMClient(cfg)

    mock_response = MagicMock()
    mock_response.usage.prompt_tokens = 50
    mock_response.usage.completion_tokens = 80
    mock_response.usage.total_tokens = 130
    mock_response.choices[0].message.content = (
        '{"foco_sessao":"Terra","estimativa_duracao_min":40,'
        '"prescricoes":[{"exercicio":"Terra romeno","series":3,"repeticoes":"6-8","rpe_alvo":7.0,"descanso_seg":120}],'
        '"observacoes_seguranca":["Coluna neutra."]}'
    )

    with patch.object(client.client.chat.completions, "create", return_value=mock_response) as create_mock:
        parsed, metrics = client.chat_structured(
            messages=[{"role": "user", "content": "Treino de terra"}],
            schema=PlanoSessaoPowerlifting,
        )

    assert create_mock.called
    assert isinstance(parsed, PlanoSessaoPowerlifting)
    assert parsed.estimativa_duracao_min == 40
    assert metrics.total_tokens == 130
