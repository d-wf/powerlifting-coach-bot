from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_calc_1rm_endpoint():
    resp = client.post("/calc/1rm", json={"weight_kg": 160.0, "reps": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert data["input_weight_kg"] == 160.0
    assert data["reps"] == 5
    assert data["average_1rm_kg"] > 160.0
    assert "epley" in data["formulas"]

    invalid = client.post("/calc/1rm", json={"weight_kg": 0, "reps": 5})
    assert invalid.status_code == 422


def test_calc_working_weight_endpoint():
    resp = client.post("/calc/working-weight", json={"one_rm_kg": 200.0, "intensity_pct": 85.0})
    assert resp.status_code == 200
    assert resp.json() == {
        "one_rm_kg": 200.0,
        "intensity_pct": 85.0,
        "target_weight_kg": 170.0,
    }

    invalid = client.post("/calc/working-weight", json={"one_rm_kg": 200.0, "intensity_pct": 110.0})
    assert invalid.status_code == 422


def test_ask_endpoint_success_and_error(monkeypatch):
    captured_calls = []

    def fake_run_coach_agent(prompt: str, max_steps: int = 5, history=None, session_id=None):
        captured_calls.append(
            {
                "prompt": prompt,
                "max_steps": max_steps,
                "history": history,
                "session_id": session_id,
            }
        )
        return {
            "answer": f"Resposta para: {prompt}",
            "tools_used": ["estimate_1rm"],
            "session_id": session_id,
        }

    monkeypatch.setattr("src.api.run_coach_agent", fake_run_coach_agent)

    ok = client.post(
        "/ask",
        json={
            "prompt": "Qual meu 1RM para 160 kg x 5?",
            "max_steps": 3,
            "session_id": "atleta-01",
            "history": [{"role": "user", "content": "Oi"}, {"role": "assistant", "content": "Olá!"}],
        },
    )
    assert ok.status_code == 200
    assert ok.json() == {
        "answer": "Resposta para: Qual meu 1RM para 160 kg x 5?",
        "tools_used": ["estimate_1rm"],
        "session_id": "atleta-01",
        "questions_used": 1,
        "questions_limit": 10,
        "session_closed": False,
    }
    assert captured_calls[0]["session_id"] == "atleta-01"
    assert len(captured_calls[0]["history"]) == 2

    empty_prompt = client.post("/ask", json={"prompt": ""})
    assert empty_prompt.status_code == 422

    def failing_run_coach_agent(prompt: str, max_steps: int = 5, history=None, session_id=None):
        raise RuntimeError("Falha simulada no agente")

    monkeypatch.setattr("src.api.run_coach_agent", failing_run_coach_agent)
    err = client.post("/ask", json={"prompt": "Teste de erro"})
    assert err.status_code == 500
    assert "Falha simulada no agente" in err.json()["detail"]


def test_coach_agent_session_history(monkeypatch):
    from types import SimpleNamespace
    from src import coach_agent

    coach_agent.clear_session_history("sessao-teste")
    seen_messages = []

    class FakeCompletions:
        def create(self, model, messages, tools, tool_choice):
            seen_messages.append(list(messages))
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content=f"Turno {len(seen_messages)}",
                            tool_calls=None,
                        )
                    )
                ]
            )

    class FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(coach_agent, "_build_openai_client", lambda: FakeClient())

    first = coach_agent.run_coach_agent("Meu supino é 140 kg.", session_id="sessao-teste")
    second = coach_agent.run_coach_agent("Qual carga para 80%?", session_id="sessao-teste")

    assert first["answer"] == "Turno 1"
    assert second["answer"] == "Turno 2"
    assert len(seen_messages[1]) == 4
    assert seen_messages[1][1] == {"role": "user", "content": "Meu supino é 140 kg."}
    assert seen_messages[1][2] == {"role": "assistant", "content": "Turno 1"}
    coach_agent.clear_session_history("sessao-teste")


def test_structured_logging_on_ask(monkeypatch, caplog):
    import json
    import logging

    def fake_run_coach_agent(prompt: str, max_steps: int = 5, history=None, session_id=None):
        return {
            "answer": "Ok",
            "tools_used": ["estimate_1rm"],
            "session_id": session_id,
        }

    monkeypatch.setattr("src.api.run_coach_agent", fake_run_coach_agent)
    with caplog.at_level(logging.INFO, logger="powerlifting_coach.api"):
        resp = client.post("/ask", json={"prompt": "Teste log", "session_id": "log-01"})

    assert resp.status_code == 200
    events = [json.loads(r.message) for r in caplog.records if r.name == "powerlifting_coach.api"]
    ask_event = next(e for e in events if e["event"] == "ask_coach_success")
    assert ask_event["session_id"] == "log-01"
    assert ask_event["tools_used"] == ["estimate_1rm"]
    assert isinstance(ask_event["latency_ms"], float)
    http_event = next(e for e in events if e["event"] == "http_request")
    assert http_event["status_code"] == 200
    assert http_event["path"] == "/ask"


def test_cors_allows_configured_origin(monkeypatch):
    import importlib
    import src.api as api_module

    test_origin = "http://localhost:5173"
    monkeypatch.setenv("CORS_ORIGINS", test_origin)
    reloaded = importlib.reload(api_module)
    cors_client = TestClient(reloaded.app)

    resp = cors_client.options(
        "/ask",
        headers={
            "Origin": test_origin,
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == test_origin


def test_coach_agent_redis_session_persistence(monkeypatch):
    from types import SimpleNamespace
    from src import coach_agent

    fake_redis_db: dict[str, str] = {}

    class FakeRedis:
        def get(self, key: str):
            return fake_redis_db.get(key)

        def setex(self, key: str, ttl: int, value: str):
            fake_redis_db[key] = value

        def delete(self, key: str):
            fake_redis_db.pop(key, None)

    class FakeCompletions:
        def create(self, model, messages, tools, tool_choice):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Resposta Redis", tool_calls=None)
                    )
                ]
            )

    class FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(coach_agent, "_get_redis_client", lambda: FakeRedis())
    monkeypatch.setattr(coach_agent, "_build_openai_client", lambda: FakeClient())

    coach_agent.clear_session_history("redis-01")
    out = coach_agent.run_coach_agent("Teste Redis", session_id="redis-01")
    assert out["answer"] == "Resposta Redis"

    saved = coach_agent.get_session_history("redis-01")
    assert saved == [
        {"role": "user", "content": "Teste Redis"},
        {"role": "assistant", "content": "Resposta Redis"},
    ]

    coach_agent.clear_session_history("redis-01")
    assert coach_agent.get_session_history("redis-01") == []
