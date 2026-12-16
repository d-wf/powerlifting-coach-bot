from src.client import LLMClient
from src.prompt_loader import load_prompt
from src.schemas import PlanoSessaoPowerlifting


def main() -> None:
    client = LLMClient()
    messages = [
        {"role": "system", "content": load_prompt()},
        {
            "role": "user",
            "content": (
                "Monte uma sessão curta de apoio para terra (deadlift) sem dor lombar, "
                "foco em saída do chão e postura, RPE 7 a 8."
            ),
        },
    ]

    plano, metricas = client.chat_structured(
        messages=messages,
        schema=PlanoSessaoPowerlifting,
        temperature=0.1,
    )
    print(plano.model_dump_json(indent=2))
    print(
        f"Métricas: prompt={metricas.prompt_tokens}, completion={metricas.completion_tokens}, "
        f"latência={metricas.latency_ms}ms, custo=${metricas.estimated_cost_usd}"
    )


if __name__ == "__main__":
    main()
