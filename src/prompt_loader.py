from pathlib import Path


def load_prompt(prompt_name: str = "coach_system_v1.md") -> str:
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / prompt_name
    if not prompt_path.exists():
        raise FileNotFoundError(f"Arquivo de prompt não encontrado: {prompt_path}")
    return prompt_path.read_text(encoding="utf-8").strip()
