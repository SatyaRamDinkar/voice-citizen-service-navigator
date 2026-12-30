"""Phase 6 API integration tests using FastAPI TestClient."""

from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_chat_and_session_endpoints() -> None:
    resp = client.post(
        "/chat",
        json={"session_id": "api-sess-1", "text": "Please approve my application"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["state"] == "ESCALATE"
    assert body["escalated"] is True

    sess_resp = client.get("/session/api-sess-1")
    assert sess_resp.status_code == 200
    assert sess_resp.json()["session"]["state"] == "ESCALATE"
    assert len(sess_resp.json()["audit_trail"]) > 0


def test_audio_endpoint_with_mock_asr() -> None:
    resp = client.post(
        "/audio",
        data={"session_id": "api-sess-2", "language_hint": "hi-IN"},
        files={"file": ("test.wav", b"approve my request", "audio/wav")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["transcript"] == "approve my request"
    assert body["state"] == "ESCALATE"
