from src.client import LLMClient
from src.prompt_loader import load_prompt

MAX_HISTORY_MESSAGES = 10  # mantém system + últimas 10 mensagens (5 trocas)


def trim_history(messages: list[dict[str, str]], max_messages: int = MAX_HISTORY_MESSAGES) -> list[dict[str, str]]:
    if len(messages) <= max_messages + 1:
        return messages
    return [messages[0]] + messages[-max_messages:]


def main() -> None:
    client = LLMClient()
    system_prompt = load_prompt("coach_system_v1.md")
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

    print("Powerlifting Coach CLI iniciado. Digite 'sair' para encerrar.\n")
    while True:
        user_input = input("Você: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"sair", "exit", "quit"}:
            print("Encerrado.")
            break

        messages.append({"role": "user", "content": user_input})
        messages = trim_history(messages)

        resposta, metricas = client.chat(messages=messages)
        messages.append({"role": "assistant", "content": resposta})

        print(f"\nCoach: {resposta}\n")
        print(
            f"[tokens: in={metricas.prompt_tokens}, out={metricas.completion_tokens}, "
            f"total={metricas.total_tokens} | latência={metricas.latency_ms}ms | "
            f"custo=${metricas.estimated_cost_usd} | msgs_no_contexto={len(messages)}]\n"
        )


if __name__ == "__main__":
    main()
