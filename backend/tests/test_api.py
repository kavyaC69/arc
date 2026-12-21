import os
from uuid import uuid4

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_arc.db"
os.environ["JWT_SECRET"] = "test-secret-with-enough-entropy-for-tests-only"

from fastapi.testclient import TestClient

from app.main import app, chunk_text, provider_text


def register(client: TestClient, email: str, workspace: str):
    email = f"{email.split('@')[0]}+{uuid4().hex[:8]}@example.com"
    response = client.post("/api/v1/auth/register", json={
        "email": email,
        "name": "Test User",
        "password": "correct-horse-battery",
        "workspace_name": workspace,
    })
    assert response.status_code == 201
    return response.json()


def test_registration_login_and_workspace_isolation():
    with TestClient(app) as client:
        first = register(client, "one@example.com", "First workspace")
        second = register(client, "two@example.com", "Second workspace")
        headers_a = {"Authorization": f"Bearer {first['access_token']}"}
        headers_b = {"Authorization": f"Bearer {second['access_token']}"}

        created = client.post("/api/v1/knowledge-bases", headers=headers_a, json={"name": "Private docs"})
        assert created.status_code == 201
        kb_id = created.json()["id"]
        assert client.get("/api/v1/knowledge-bases", headers=headers_b).json() == []
        assert client.post("/api/v1/documents?knowledge_base_id=" + kb_id, headers=headers_b, files={"file": ("sample.txt", b"secret", "text/plain")}).status_code == 404

        login = client.post("/api/v1/auth/login", json={"email": first["user"]["email"], "password": "correct-horse-battery"})
        assert login.status_code == 200
        assert login.json()["user"]["workspace_id"] == first["user"]["workspace_id"]


def test_upload_retrieval_citations_and_usage():
    with TestClient(app) as client:
        account = register(client, "rag@example.com", "Research")
        headers = {"Authorization": f"Bearer {account['access_token']}"}
        kb = client.post("/api/v1/knowledge-bases", headers=headers, json={"name": "Notes"}).json()
        conversation = client.post("/api/v1/conversations", headers=headers, json={"knowledge_base_id": kb["id"], "title": "Climate question"}).json()
        upload = client.post(f"/api/v1/documents?knowledge_base_id={kb['id']}", headers=headers,
                             files={"file": ("climate.txt", b"The project target is 2030 and the data source is the annual climate report.", "text/plain")})
        assert upload.status_code == 201
        answer = client.post("/api/v1/chat/completions", headers=headers,
                             json={"question": "What is the project target?", "knowledge_base_id": kb["id"], "conversation_id": conversation["id"]})
        assert answer.status_code == 200
        assert answer.json()["mock"] is True
        assert answer.json()["citations"][0]["filename"] == "climate.txt"
        history = client.get(f"/api/v1/conversations/{conversation['id']}", headers=headers).json()
        assert [message["role"] for message in history["messages"]] == ["user", "assistant"]
        assert client.get("/api/v1/conversations", headers=headers).json()[0]["title"] == "Climate question"
        assert client.get("/api/v1/usage", headers=headers).json()["requests"] == 1


def test_upload_rejects_unsupported_type_and_health():
    with TestClient(app) as client:
        account = register(client, "health@example.com", "Health")
        headers = {"Authorization": f"Bearer {account['access_token']}"}
        kb = client.post("/api/v1/knowledge-bases", headers=headers, json={"name": "Files"}).json()
        response = client.post(f"/api/v1/documents?knowledge_base_id={kb['id']}", headers=headers,
                               files={"file": ("program.exe", b"not allowed", "application/octet-stream")})
        assert response.status_code == 415
        assert client.get("/health/live").json()["status"] == "ok"
        assert client.get("/health/ready").json()["status"] == "ready"


def test_refresh_rotation_rejects_replay_and_logout_revokes():
    with TestClient(app) as client:
        account = register(client, "sessions@example.com", "Sessions")
        old_refresh = account["refresh_token"]
        rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
        assert rotated.status_code == 200
        new_refresh = rotated.json()["refresh_token"]
        assert new_refresh != old_refresh
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh}).status_code == 401
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 200
        assert client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh}).status_code == 200
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_refresh}"}).status_code == 401


def test_chunking_bounds_chunk_size_and_keeps_overlap():
    source = " ".join(f"segment-{i}" for i in range(800))
    chunks = chunk_text(source, target_chars=320, overlap_chars=40)
    assert len(chunks) > 10
    assert all(len(chunk) <= 320 for chunk in chunks)
    assert any(set(chunks[i].split()[-4:]) & set(chunks[i + 1].split()[:4]) for i in range(len(chunks) - 1))


def test_provider_response_normalization():
    assert provider_text("gemini", {"candidates": [{"content": {"parts": [{"text": "grounded"}]}}]}) == "grounded"
    assert provider_text("anthropic", {"content": [{"type": "text", "text": "answer"}]}) == "answer"
    assert provider_text("openai", {"choices": [{"message": {"content": "response"}}]}) == "response"
