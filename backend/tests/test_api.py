import os
from uuid import uuid4

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_arc.db"
os.environ["JWT_SECRET"] = "test-secret-with-enough-entropy-for-tests-only"

from fastapi.testclient import TestClient

from app.main import app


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
