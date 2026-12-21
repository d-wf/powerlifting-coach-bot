# Módulo 05 — Frontend Web (PowerCoach Pro), Redis e Docker Compose

## O que foi implementado
1. **Frontend Web (`frontend/`):**
   - **React + Vite + TypeScript + Tailwind CSS v4** com identidade **PowerCoach Pro** (tema Azul Marinho, Branco e acento Vermelho SBD).
   - `src/api.ts`: cliente tipado consumindo `VITE_API_URL` (configurável em `frontend/.env`).
   - `src/components/ChatPanel.tsx`: chat multi-turno (`session_id`), `textarea` com `Shift+Enter` para quebrar linha e badges das ferramentas usadas.
   - `src/components/CalculatorsPanel.tsx`: calculadoras de 1RM (fórmulas capitalizadas) e carga por % de 1RM.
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
