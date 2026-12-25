from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import app.main as main


def create_account(client):
    response = client.post("/api/auth/register", json={"full_name": "Test User", "email": "test@example.com", "password": "correct horse battery"})
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health_and_task_crud_use_isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG", replace(main.CONFIG, database_path=tmp_path / "api.db"))
    with TestClient(main.app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        headers = create_account(client)
        created = client.post("/api/tasks", json={"title": "Review migration", "priority": "High", "estimated_duration_minutes": 30}, headers=headers)
        assert created.status_code == 201
        task_id = created.json()["id"]
        assert client.get(f"/api/tasks/{task_id}", headers=headers).json()["title"] == "Review migration"
        assert client.patch(f"/api/tasks/{task_id}/status", json={"status": "Completed"}, headers=headers).json()["status"] == "Completed"
        assert client.delete(f"/api/tasks/{task_id}", headers=headers).status_code == 204


def test_task_validation_and_not_found_statuses(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG", replace(main.CONFIG, database_path=tmp_path / "api.db"))
    with TestClient(main.app) as client:
        assert client.get("/api/tasks").status_code == 401
        headers = create_account(client)
        assert client.post("/api/tasks", json={"title": "  "}, headers=headers).status_code == 422
        assert client.get("/api/tasks/9999", headers=headers).status_code == 404
        assert client.post("/api/auth/login", json={"email": "test@example.com", "password": "wrong"}).status_code == 401
        changed_email = client.patch("/api/auth/email", json={"email": "updated@example.com", "current_password": "correct horse battery"}, headers=headers)
        assert changed_email.status_code == 200
        assert changed_email.json()["email"] == "updated@example.com"
        changed_password = client.patch("/api/auth/password", json={"current_password": "correct horse battery", "new_password": "a much stronger test password"}, headers=headers)
        assert changed_password.status_code == 200
        assert client.post("/api/auth/login", json={"email": "updated@example.com", "password": "correct horse battery"}).status_code == 401
        login_response = client.post("/api/auth/login", json={"email": "updated@example.com", "password": "a much stronger test password"})
        assert login_response.status_code == 200
        assert client.post("/api/auth/register", json={"full_name": "Other User", "email": "other@example.com", "password": "correct horse battery"}).status_code == 403
        assert client.post("/api/auth/logout", headers=headers).status_code == 204
        assert client.get("/api/tasks", headers=headers).status_code == 401


def test_dashboard_and_planner_routes_return_database_backed_payloads(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG", replace(main.CONFIG, database_path=tmp_path / "api.db"))
    with TestClient(main.app) as client:
        headers = create_account(client)
        assert client.get("/api/dashboard/summary", headers=headers).json()["metrics"]["total_tasks"] == 0
        result = client.post("/api/planner/generate", json={"plan_date": "2026-12-24", "available_hours": 2}, headers=headers)
        assert result.status_code == 200
        assert result.json()["items"] == []


def test_ai_status_and_chat_with_mocked_ollama(tmp_path, monkeypatch):
    import requests

    monkeypatch.setattr(main, "CONFIG", replace(main.CONFIG, database_path=tmp_path / "api.db"))

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    def fake_get(url, timeout=3):
        return FakeResponse({"models": [{"name": main.CONFIG.ollama_model}]})

    def fake_post(url, json=None, timeout=60):
        assert json["model"] == main.CONFIG.ollama_model
        assert '"Finish Q4 report"' in json["messages"][0]["content"]
        return FakeResponse({"message": {"content": "Focus on Finish Q4 report first."}})

    monkeypatch.setattr(requests, "get", fake_get)
    monkeypatch.setattr(requests, "post", fake_post)

    with TestClient(main.app) as client:
        headers = create_account(client)
        client.post("/api/tasks", json={"title": "Finish Q4 report", "priority": "High"}, headers=headers)

        status = client.get("/api/ai/status", headers=headers)
        assert status.status_code == 200
        assert status.json()["model_available"] is True

        chat = client.post("/api/ai/chat", json={"message": "What should I focus on?"}, headers=headers)
        assert chat.status_code == 200
        data = chat.json()
        assert data["assistant_message"] == "Focus on Finish Q4 report first."
        assert data["is_suggestion_only"] is True
        assert data["session_id"] >= 1

        convs = client.get("/api/ai/conversations", headers=headers)
        assert convs.status_code == 200
        assert len(convs.json()) == 1


def test_ai_chat_returns_503_when_ollama_offline(tmp_path, monkeypatch):
    import requests

    monkeypatch.setattr(main, "CONFIG", replace(main.CONFIG, database_path=tmp_path / "api.db"))

    def fail_get(url, timeout=3):
        raise requests.ConnectionError("Connection refused")

    monkeypatch.setattr(requests, "get", fail_get)

    with TestClient(main.app) as client:
        headers = create_account(client)
        status = client.get("/api/ai/status", headers=headers)
        assert status.status_code == 200
        assert status.json()["is_available"] is False

        chat = client.post("/api/ai/chat", json={"message": "Hello"}, headers=headers)
        assert chat.status_code == 503


def test_goals_crud_and_prioritization(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG", replace(main.CONFIG, database_path=tmp_path / "api.db"))
    with TestClient(main.app) as client:
        headers = create_account(client)
        created = client.post(
            "/api/goals",
            json={"title": "Ship LifeOS v2", "description": "Upgrade UI", "progress": 20, "status": "Active"},
            headers=headers,
        )
        assert created.status_code == 201
        goal_id = created.json()["id"]

        updated = client.put(
            f"/api/goals/{goal_id}",
            json={"title": "Ship LifeOS v2.0", "progress": 60, "status": "Active"},
            headers=headers,
        )
        assert updated.status_code == 200
        assert updated.json()["title"] == "Ship LifeOS v2.0"
        assert updated.json()["progress"] == 60

        client.post(
            "/api/tasks",
            json={"title": "Polish dashboard", "priority": "High", "goal_id": goal_id, "deadline": "2026-12-25"},
            headers=headers,
        )
        prio = client.get("/api/prioritization", headers=headers)
        assert prio.status_code == 200
        assert len(prio.json()) == 1
        assert prio.json()[0]["goal_title"] == "Ship LifeOS v2.0"

        assert client.delete(f"/api/goals/{goal_id}", headers=headers).status_code == 204
        assert client.get(f"/api/goals/{goal_id}", headers=headers).status_code == 404
