# Módulo 03 — Agentes, Ferramentas (*Tool Calling*) e Avaliação

## O que foi implementado
1. **Ferramentas determinísticas e de consulta (`src/coach_tools.py`):** cálculo multi-fórmula de 1RM (`estimate_1rm`), cálculo de carga por percentual (`working_weight_from_1rm`) e busca no índice Chroma (`search_training_docs`).
2. **Loop de agente (`src/coach_agent.py`):** ciclo de *chat completions* com `tools` e `tool_choice="auto"`, execução das ferramentas e retorno da resposta final.
3. **Embeddings semânticos (`src/rag_index.py` e `src/rag_retriever.py`):** migração de `LocalHashEmbeddingFunction` para `AzureEmbeddingFunction` usando `text-embedding-3-small` no Azure Foundry sobre os 6.290 chunks em `data/chroma/`.
4. **Avaliação RAG (`src/rag_eval.py`):** execução de casos de teste cobrindo *peaking/tapering*, fadiga de *deadlift*, filtro por pasta e perguntas fora do domínio, gerando `data/eval_m03_rag.json`.

## Checkpoint e Validação
- Suíte de testes em `tests/test_m03.py`.
- Lembrete operacional: caso uma chave de API tenha sido exposta em captura de tela durante os testes, rotacioná-la no portal do Azure.
