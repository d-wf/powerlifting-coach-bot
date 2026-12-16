# Módulo 02 — Pipeline RAG Local (Powerlifting Coach)

## Arquitetura Implementada
1. **Ingestão (`src/rag_ingest.py`):** Varre `data/raw/` recursivamente (`*.pdf`), extrai texto com `pypdf`, regista metadados (`source_file`, `relative_path`, `folder`, `page`) e lista PDFs sem texto selecionável (candidatos a OCR/visão).
2. **Chunking (`src/rag_chunking.py`):** Divide as páginas com `RecursiveCharacterTextSplitter` (`chunk_size=900`, `chunk_overlap=150`), preservando metadados e adicionando `chunk_index` e `total_chunks_in_page`.
3. **Indexação Vetorial (`src/rag_index.py`):** Persiste a coleção `powerlifting_docs` em `data/chroma/` em lotes de 250 chunks usando `LocalHashEmbeddingFunction` local (384 dims, distância cosseno).
4. **Retriever (`src/rag_retriever.py`):** Consulta `data/chroma/` com suporte a `top_k` e filtro por `folder`.
5. **Orquestração RAG (`src/rag_coach.py`):** Monta o contexto com `[Fonte X: arquivo.pdf, p. Y]` e invoca o modelo de chat com instrução de grounding e citação.

## Limitações Conhecidas e Próximas Evoluções
- **Embeddings:** `LocalHashEmbeddingFunction` é útil para testes locais rápidos sem dependência de ONNX/rede, mas deve ser substituído por embeddings semânticos reais (`text-embedding-3-small` ou modelo local funcional) para melhor recuperação semântica.
- **PDFs de imagem / escaneados:** Arquivos sem texto embutido requerem fallback com OCR ou modelo multimodal/Document Intelligence.
- **Qualidade de extração:** Alguns PDFs com fontes/colunas complexas apresentam espaços ou quebras irregulares no texto extraído pelo `pypdf`.
