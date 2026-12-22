from types import SimpleNamespace

from fastapi.testclient import TestClient

from src import coach_agent
from src.api import app

client = TestClient(app)


def _sample_profile() -> dict:
    return {
        "name": "Diogo",
        "sex": "masculino",
        "age": 28,
        "height_cm": 178.0,
        "bodyweight_kg": 93.0,
        "training_experience": "3_a_6_anos",
        "squat_1rm_kg": 200.0,
        "bench_1rm_kg": 140.0,
        "deadlift_1rm_kg": 240.0,
        "goals": ["Força máxima", "Preparação para competição"],
        "competition_date": "2027-03-15",
        "training_days": ["Seg", "Ter", "Qui", "Sex"],
        "sleep_hours": 7.5,
        "recovery_capacity": "moderada",
        "injury_history": "Leve desconforto no ombro direito",
        "equipment_and_restrictions": "Rack, barra olímpica, cinto e joelheiras; sem restrições médicas",
    }


def test_profile_endpoints_roundtrip_and_validation():
    session_id = "perfil-teste-01"
    coach_agent.clear_athlete_profile(session_id)

    empty_resp = client.get(f"/profile/{session_id}")
    assert empty_resp.status_code == 200
    assert empty_resp.json() == {"session_id": session_id, "profile": None}

    payload = _sample_profile()
    save_resp = client.put(f"/profile/{session_id}", json=payload)
    assert save_resp.status_code == 200
    assert save_resp.json()["profile"]["squat_1rm_kg"] == 200.0

    get_resp = client.get(f"/profile/{session_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["profile"] == payload

    invalid_resp = client.put(
        f"/profile/{session_id}",
        json={**payload, "training_days": []},
    )
    assert invalid_resp.status_code == 422

    coach_agent.clear_athlete_profile(session_id)


def test_coach_agent_injects_saved_profile_into_system_prompt(monkeypatch):
    session_id = "perfil-injeção-01"
    coach_agent.clear_session_history(session_id)
    coach_agent.clear_athlete_profile(session_id)


def test_feedback_endpoints_and_context_injection(monkeypatch):
    session_id = "feedback-teste-01"
    coach_agent.clear_weekly_feedbacks(session_id)


def test_ask_rate_limit_24h(monkeypatch):
    session_id = "ratelimit-teste-01"
    coach_agent.clear_rate_limit(session_id)
    monkeypatch.setenv("RATE_LIMIT_MAX_QUESTIONS", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "86400")
    monkeypatch.setattr(
        "src.api.run_coach_agent",
        lambda prompt, max_steps=5, history=None, session_id=None: {
            "answer": "Ok",
            "tools_used": [],
            "session_id": session_id,
        },
    )

    r1 = client.post("/ask", json={"prompt": "Pergunta 1", "session_id": session_id})
    r2 = client.post("/ask", json={"prompt": "Pergunta 2", "session_id": session_id})
    r3 = client.post("/ask", json={"prompt": "Pergunta 3", "session_id": session_id})

    assert r1.status_code == 200
    assert r1.json()["questions_used"] == 1
    assert r1.json()["session_closed"] is False
    assert r2.status_code == 200
    assert r2.json()["questions_used"] == 2
    assert r2.json()["session_closed"] is True
    assert r3.status_code == 429
    assert "24h" in r3.json()["detail"]

    coach_agent.clear_rate_limit(session_id)

    empty = client.get(f"/feedback/{session_id}")
    assert empty.status_code == 200
    assert empty.json() == {"session_id": session_id, "feedbacks": []}

    fb_payload = {
        "week_label": "Bloco 1 (Semanas 1-4)",
        "fatigue_level": "moderada",
        "completed_as_planned": True,
        "joint_pain": "Nenhuma",
        "notes": "Agachamento subiu fácil",
    }
    created = client.post(f"/feedback/{session_id}", json=fb_payload)
    assert created.status_code == 200
    assert len(created.json()["feedbacks"]) == 1
    assert created.json()["feedbacks"][0]["week_label"] == "Bloco 1 (Semanas 1-4)"

    coach_agent.clear_weekly_feedbacks(session_id)


def test_ask_rate_limit_24h(monkeypatch):
    session_id = "ratelimit-teste-01"
    coach_agent.clear_rate_limit(session_id)
    monkeypatch.setenv("RATE_LIMIT_MAX_QUESTIONS", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "86400")
    monkeypatch.setattr(
        "src.api.run_coach_agent",
        lambda prompt, max_steps=5, history=None, session_id=None: {
            "answer": "Ok",
            "tools_used": [],
            "session_id": session_id,
        },
    )

    r1 = client.post("/ask", json={"prompt": "Pergunta 1", "session_id": session_id})
    r2 = client.post("/ask", json={"prompt": "Pergunta 2", "session_id": session_id})
    r3 = client.post("/ask", json={"prompt": "Pergunta 3", "session_id": session_id})

    assert r1.status_code == 200
    assert r1.json()["questions_used"] == 1
    assert r1.json()["session_closed"] is False
    assert r2.status_code == 200
    assert r2.json()["questions_used"] == 2
    assert r2.json()["session_closed"] is True
    assert r3.status_code == 429
    assert "24h" in r3.json()["detail"]

    coach_agent.clear_rate_limit(session_id)
    coach_agent.save_athlete_profile(session_id, _sample_profile())

    captured_messages = []

    class FakeCompletions:
        def create(self, model, messages, tools, tool_choice):
            captured_messages.append(list(messages))
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Plano ajustado ao seu perfil.", tool_calls=None)
                    )
                ]
            )

    class FakeClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(coach_agent, "_build_openai_client", lambda: FakeClient())

    out = coach_agent.run_coach_agent("Como devo dividir meu treino?", session_id=session_id)
    assert out["answer"] == "Plano ajustado ao seu perfil."

    system_msg = captured_messages[0][0]["content"]
    assert "Nome: Diogo" in system_msg
    assert "Sexo: masculino" in system_msg
    assert "Altura: 178.0 cm" in system_msg
    assert "Agachamento 200.0 kg" in system_msg
    assert "Supino 140.0 kg" in system_msg
    assert "Terra 240.0 kg" in system_msg
    assert "Seg, Ter, Qui, Sex" in system_msg
    assert "7.5 h/noite" in system_msg
    assert "2027-03-15" in system_msg
    assert "ombro direito" in system_msg

    coach_agent.clear_session_history(session_id)
    coach_agent.clear_athlete_profile(session_id)


def test_feedback_endpoints_and_context_injection(monkeypatch):
    session_id = "feedback-teste-01"
    coach_agent.clear_weekly_feedbacks(session_id)


def test_ask_rate_limit_24h(monkeypatch):
    session_id = "ratelimit-teste-01"
    coach_agent.clear_rate_limit(session_id)
    monkeypatch.setenv("RATE_LIMIT_MAX_QUESTIONS", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "86400")
    monkeypatch.setattr(
        "src.api.run_coach_agent",
        lambda prompt, max_steps=5, history=None, session_id=None: {
            "answer": "Ok",
            "tools_used": [],
            "session_id": session_id,
        },
    )

    r1 = client.post("/ask", json={"prompt": "Pergunta 1", "session_id": session_id})
    r2 = client.post("/ask", json={"prompt": "Pergunta 2", "session_id": session_id})
    r3 = client.post("/ask", json={"prompt": "Pergunta 3", "session_id": session_id})

    assert r1.status_code == 200
    assert r1.json()["questions_used"] == 1
    assert r1.json()["session_closed"] is False
    assert r2.status_code == 200
    assert r2.json()["questions_used"] == 2
    assert r2.json()["session_closed"] is True
    assert r3.status_code == 429
    assert "24h" in r3.json()["detail"]

    coach_agent.clear_rate_limit(session_id)

    empty = client.get(f"/feedback/{session_id}")
    assert empty.status_code == 200
    assert empty.json() == {"session_id": session_id, "feedbacks": []}

    fb_payload = {
        "week_label": "Bloco 1 (Semanas 1-4)",
        "fatigue_level": "moderada",
        "completed_as_planned": True,
        "joint_pain": "Nenhuma",
        "notes": "Agachamento subiu fácil",
    }
    created = client.post(f"/feedback/{session_id}", json=fb_payload)
    assert created.status_code == 200
    assert len(created.json()["feedbacks"]) == 1
    assert created.json()["feedbacks"][0]["week_label"] == "Bloco 1 (Semanas 1-4)"

    coach_agent.clear_weekly_feedbacks(session_id)


def test_ask_rate_limit_24h(monkeypatch):
    session_id = "ratelimit-teste-01"
    coach_agent.clear_rate_limit(session_id)
    monkeypatch.setenv("RATE_LIMIT_MAX_QUESTIONS", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "86400")
    monkeypatch.setattr(
        "src.api.run_coach_agent",
        lambda prompt, max_steps=5, history=None, session_id=None: {
            "answer": "Ok",
            "tools_used": [],
            "session_id": session_id,
        },
    )

    r1 = client.post("/ask", json={"prompt": "Pergunta 1", "session_id": session_id})
    r2 = client.post("/ask", json={"prompt": "Pergunta 2", "session_id": session_id})
    r3 = client.post("/ask", json={"prompt": "Pergunta 3", "session_id": session_id})

    assert r1.status_code == 200
    assert r1.json()["questions_used"] == 1
    assert r1.json()["session_closed"] is False
    assert r2.status_code == 200
    assert r2.json()["questions_used"] == 2
    assert r2.json()["session_closed"] is True
    assert r3.status_code == 429
    assert "24h" in r3.json()["detail"]

    coach_agent.clear_rate_limit(session_id)
