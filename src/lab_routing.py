from config.settings import settings
from src.client import LLMClient
from src.prompt_loader import load_prompt

PERGUNTAS = [
    ("simples", "O que significa RIR 2 em uma série de agachamento?"),
    (
        "complexa",
        "Explique como ajustar o volume semanal e o RPE ao longo de 4 semanas "
        "quando um atleta de powerlifting começa a apresentar fadiga acumulada no terra.",
    ),
]


def main() -> None:
    system_prompt = load_prompt("coach_system_v1.md")
    client = LLMClient(settings)

    for tipo, pergunta in PERGUNTAS:
        if tipo == "simples":
            rota = "rapida_economica"
            temp, max_tok = 0.1, 180
        else:
            rota = "analise_detalhada"
            temp, max_tok = 0.3, 500

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": pergunta},
        ]
        resposta, metricas = client.chat(
            messages=messages,
            temperature=temp,
            max_tokens=max_tok,
        )

        print("=" * 70)
        print(f"Pergunta ({tipo}) -> Rota: {rota} | model={metricas.model} | max_tokens={max_tok}")
        print(
            f"Métricas: in={metricas.prompt_tokens}, out={metricas.completion_tokens}, "
            f"latência={metricas.latency_ms}ms, custo=${metricas.estimated_cost_usd}"
        )
        print("-" * 70)
        print(resposta.strip())


if __name__ == "__main__":
    main()
