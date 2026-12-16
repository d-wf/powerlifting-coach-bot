from src.client import LLMClient

PROMPT = (
    "Explique de forma objetiva como ajustar o volume e a intensidade "
    "(RPE/RIR) em um bloco de pico de 4 semanas para powerlifting."
)

CENARIOS = [
    {"nome": "deterministico_curto", "temperature": 0.1, "max_tokens": 220},
    {"nome": "equilibrado_medio", "temperature": 0.3, "max_tokens": 450},
    {"nome": "mais_variado", "temperature": 0.8, "max_tokens": 450},
]


def main() -> None:
    client = LLMClient()
    messages = [{"role": "user", "content": PROMPT}]

    for cenario in CENARIOS:
        resposta, metricas = client.chat(
            messages=messages,
            temperature=cenario["temperature"],
            max_tokens=cenario["max_tokens"],
        )
        print("=" * 70)
        print(
            f"Cenário: {cenario['nome']} | temp={cenario['temperature']} | "
            f"max_tokens={cenario['max_tokens']}"
        )
        print(
            f"Métricas: prompt={metricas.prompt_tokens}, "
            f"completion={metricas.completion_tokens}, total={metricas.total_tokens}, "
            f"latência={metricas.latency_ms}ms, custo=${metricas.estimated_cost_usd}"
        )
        print("-" * 70)
        print(resposta.strip())


if __name__ == "__main__":
    main()
