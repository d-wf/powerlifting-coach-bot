# Powerlifting Coach Bot — Módulo 01 (LLM Core)

Base de engenharia para um assistente de treinamento e **powerlifting** (agachamento, supino e levantamento terra), preparada para evoluir nos próximos módulos do roadmap de AI Engineer (RAG sobre livros/PDFs, agentes/ferramentas, avaliação e observabilidade).

## Estrutura do Módulo 01

- `config/settings.py`: configuração tipada via variáveis de ambiente (`.env`).
- `prompts/coach_system_v1.md` e `src/prompt_loader.py`: _system prompt_ versionado com regras de domínio, limites de segurança e exemplos _few-shot_.
- `src/client.py` e `src/metrics.py`: abstração de cliente compatível com Azure OpenAI/Foundry, OpenAI e Ollama, com `timeout`, _retry_ com _backoff_ exponencial, _structured outputs_ (`JSON Schema` estrito) e métricas de tokens, latência e custo estimado.
- `src/lab_params.py`: experimento de `temperature` e `max_tokens`.
- `src/lab_structured.py`: geração de prescrição de sessão validada por schema Pydantic (`PlanoSessaoPowerlifting`).
- `src/cli.py`: chat interativo no terminal com janela de histórico de curto prazo.
- `src/lab_routing.py`: comparativo de perfis/rotas (`rapida_economica` vs. `analise_detalhada`).
- `tests/test_m01.py`: testes unitários com `pytest` (sem chamadas reais à API).

## Como executar

1. Crie o ambiente virtual e instale as dependências:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
