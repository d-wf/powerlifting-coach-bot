# Módulo 05 — Frontend Web (PowerCoach Pro), Redis e Docker Compose

## O que foi implementado
1. **Frontend Web (`frontend/`):**
   - **React + Vite + TypeScript + Tailwind CSS v4** com identidade **PowerCoach Pro** (tema Azul Marinho, Branco e acento Vermelho SBD).
   - `src/api.ts`: cliente tipado consumindo `VITE_API_URL` (configurável em `frontend/.env`).
   - `src/components/ChatPanel.tsx`: chat multi-turno (`session_id`), `textarea` com `Shift+Enter`, renderização de tabelas Markdown em HTML, exportação em PDF (`src/utils/pdfExport.ts` com `jspdf`), trava de feedback antes de gerar próximas semanas e controle gradual de perguntas (aviso na 5ª, alerta na 9ª e bloqueio de 24h na 10ª).
   - `src/components/ProfileWizardModal.tsx`: wizard inline em 2 passos coletando os 14 pontos essenciais do aluno (`GET/PUT /profile/{session_id}`), com disparo silencioso da periodização inicial ao salvar.
   - `src/components/FeedbackModal.tsx`: registro de feedback semanal (`GET/POST /feedback/{session_id}`) injetado no contexto do treinador.
   - `src/components/CalculatorsPanel.tsx`: calculadoras de 1RM (fórmulas capitalizadas) e carga por % de 1RM.
   - `src/App.tsx`: cabeçalho com `public/logo.png` e rodapé com status `Active` / `Inactive`.
   - Servido também diretamente pelo FastAPI em `/app` e `/` (`src/api.py`).
   - Testes automatizados com **Vitest + React Testing Library** em `src/App.test.tsx` (`npm test`).
2. **Persistência de sessões com Redis (`src/coach_agent.py` e `config/settings.py`):**
   - Suporte opcional via `REDIS_URL` e `REDIS_SESSION_TTL_SECONDS` (com fallback automático para memória caso `REDIS_URL` não esteja definida).
3. **Orquestração Docker (`docker-compose.yml` e `frontend/Dockerfile`):**
   - Serviços `redis`, `api` e `frontend` (Nginx) configuráveis por variáveis de ambiente.

## Execução
```powershell
# Testes do frontend
cd frontend
npm test

# Subir stack completa via Docker Compose
docker compose up --build
```
