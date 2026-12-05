from fastapi.testclient import TestClient

from app.main import app, frontend_dist


def test_health_reflects_initialized_agent_and_memory_without_external_calls(monkeypatch):
    http = TestClient(app)
    monkeypatch.setattr(app.state, "agent", None, raising=False)
    monkeypatch.setattr(app.state, "memory_service", None, raising=False)
    assert http.get("/health").json() == {"status": "ok", "agent_ready": False, "memory_available": False}
    monkeypatch.setattr(app.state, "agent", object())
    monkeypatch.setattr(app.state, "memory_service", object())
    assert http.get("/health").json()["agent_ready"] is True
    assert http.get("/health").json()["memory_available"] is True


def test_web_entry_serves_current_build_and_keeps_api_routes(monkeypatch):
    http = TestClient(app)
    result = http.get("/")
    if (frontend_dist / "index.html").is_file():
        assert result.status_code == 200
        assert "栖知" in result.text
        assert "/assets/" in result.text
    else:
        assert result.status_code == 503
    monkeypatch.setattr(app.state, "memory_service", None, raising=False)
    assert http.get("/api/v1/memories").status_code == 503
    assert http.post("/api/v1/chat/messages", json={"message": " "}).status_code == 422
