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
    def fake_run_coach_agent(prompt: str, max_steps: int = 5):
        return {
            "answer": f"Resposta para: {prompt}",
            "tools_used": ["estimate_1rm"],
        }

    monkeypatch.setattr("src.api.run_coach_agent", fake_run_coach_agent)

    ok = client.post("/ask", json={"prompt": "Qual meu 1RM para 160 kg x 5?", "max_steps": 3})
    assert ok.status_code == 200
    assert ok.json() == {
        "answer": "Resposta para: Qual meu 1RM para 160 kg x 5?",
        "tools_used": ["estimate_1rm"],
    }

    empty_prompt = client.post("/ask", json={"prompt": ""})
    assert empty_prompt.status_code == 422

    def failing_run_coach_agent(prompt: str, max_steps: int = 5):
        raise RuntimeError("Falha simulada no agente")

    monkeypatch.setattr("src.api.run_coach_agent", failing_run_coach_agent)
    err = client.post("/ask", json={"prompt": "Teste de erro"})
    assert err.status_code == 500
    assert "Falha simulada no agente" in err.json()["detail"]
