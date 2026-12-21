import asyncio
import os
from uuid import uuid4

import pytest

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_arc.db"
os.environ["JWT_SECRET"] = "test-secret-with-enough-entropy-for-tests-only"

from fastapi.testclient import TestClient

from app import main
from app.main import app, chunk_text, enforce_citations, provider_text, provider_usage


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
        prompt = client.post("/api/v1/prompts", headers=headers_a, json={
            "name": "Grounded answer", "description": "Keep responses evidence based.",
            "system_prompt": "Answer clearly.", "user_template": "{{question}}",
        })
        assert prompt.status_code == 201
        prompt_id = prompt.json()["id"]
        assert client.get(f"/api/v1/prompts/{prompt_id}", headers=headers_b).status_code == 404
        new_version = client.post(f"/api/v1/prompts/{prompt_id}/versions", headers=headers_a, json={
            "name": "Grounded answer", "description": "Revised.",
            "system_prompt": "Answer with short evidence.", "user_template": "{{question}}",
        })
        assert new_version.status_code == 201
        assert new_version.json()["version"] == 2
        assert client.get(f"/api/v1/prompts/{prompt_id}", headers=headers_a).json()["current_version"] == 2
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
        events = client.get("/api/v1/audit-events", headers=headers).json()
        assert {event["action"] for event in events} >= {"workspace.created", "knowledge_base.created", "document.uploaded", "chat.completed"}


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


def test_citations_are_limited_to_retrieved_sources():
    sources = [{"filename": "report.pdf", "chunk": 2}]
    answer = "Supported [report.pdf · section 2]. Fake [other.pdf · section 9]."
    checked = enforce_citations(answer, sources)
    assert "[report.pdf · section 2]" in checked
    assert "other.pdf" not in checked
    assert enforce_citations("The answer is 42.", sources).endswith("Sources: [report.pdf · section 2]")


def test_provider_usage_uses_reported_token_counts():
    assert provider_usage("gemini", {"usageMetadata": {"promptTokenCount": 31, "candidatesTokenCount": 8}}, "q", "a") == (31, 8)
    assert provider_usage("anthropic", {"usage": {"input_tokens": 17, "output_tokens": 6}}, "q", "a") == (17, 6)
    assert provider_usage("openai", {"usage": {"prompt_tokens": 20, "completion_tokens": 4}}, "q", "a") == (20, 4)


def test_gateway_only_uses_configured_fallback(monkeypatch):
    calls = []

    async def fake_provider(prompt, provider):
        calls.append(provider)
        if provider == "gemini":
            raise RuntimeError("primary failed")
        return "answer", provider, "model", 2, 1

    monkeypatch.setattr(main, "ARC_LLM_PROVIDER", "gemini")
    monkeypatch.setattr(main, "ARC_LLM_FALLBACK_PROVIDER", "none")
    monkeypatch.setattr(main, "generate_with_provider", fake_provider)
    with pytest.raises(RuntimeError, match="primary failed"):
        asyncio.run(main.generate_answer("prompt"))
    assert calls == ["gemini"]

    calls.clear()
    monkeypatch.setattr(main, "ARC_LLM_FALLBACK_PROVIDER", "openai")
    assert asyncio.run(main.generate_answer("prompt"))[1] == "openai"
    assert calls == ["gemini", "openai"]


def test_http_only_cookie_session_mode(monkeypatch):
    monkeypatch.setattr(main, "COOKIE_AUTH_ENABLED", True)
    with TestClient(app) as client:
        account = register(client, "cookies@example.com", "Cookie workspace")
        assert "access_token" not in account
        assert client.get("/api/v1/auth/me").status_code == 200
        rotated = client.post("/api/v1/auth/refresh", json={})
        assert rotated.status_code == 200
        assert rotated.json() == {"status": "refreshed"}
        assert client.get("/api/v1/auth/me").status_code == 200
        assert client.post("/api/v1/auth/logout", json={}).status_code == 200
        assert client.get("/api/v1/auth/me").status_code == 401


def test_workspace_membership_switch_and_roles():
    with TestClient(app) as client:
        owner = register(client, "team-owner@example.com", "Team workspace")
        member = register(client, "team-member@example.com", "Personal workspace")
        owner_headers = {"Authorization": f"Bearer {owner['access_token']}"}
        member_headers = {"Authorization": f"Bearer {member['access_token']}"}
        added = client.post("/api/v1/workspaces/members", headers=owner_headers, json={
            "email": member["user"]["email"], "role": "member",
        })
        assert added.status_code == 201
        assert client.get("/api/v1/workspaces/members", headers=owner_headers).json()[-1]["role"] == "member"
        available = client.get("/api/v1/auth/workspaces", headers=member_headers).json()
        target = next(workspace for workspace in available if workspace["name"] == "Team workspace")
        switched = client.post("/api/v1/auth/switch-workspace", headers=member_headers, json={
            "workspace_id": target["id"], "refresh_token": member["refresh_token"],
        })
        assert switched.status_code == 200
        switched_headers = {"Authorization": f"Bearer {switched.json()['access_token']}"}
        assert client.get("/api/v1/auth/me", headers=switched_headers).json()["workspace_id"] == target["id"]
        assert client.post("/api/v1/knowledge-bases", headers=switched_headers,
                           json={"name": "Members cannot administer"}).status_code == 403


def test_evaluation_dataset_run_and_workspace_isolation():
    with TestClient(app) as client:
        first = register(client, "eval@example.com", "Evaluation")
        second = register(client, "eval-other@example.com", "Other evaluation")
        headers = {"Authorization": f"Bearer {first['access_token']}"}
        other_headers = {"Authorization": f"Bearer {second['access_token']}"}
        kb = client.post("/api/v1/knowledge-bases", headers=headers, json={"name": "Evaluation sources"}).json()
        client.post(f"/api/v1/documents?knowledge_base_id={kb['id']}", headers=headers,
                    files={"file": ("handbook.txt", b"The launch date is 2030 and the owner is Research Operations.", "text/plain")})
        dataset = client.post("/api/v1/evaluations", headers=headers, json={"name": "Launch facts", "cases": [
            {"question": "What is the launch date?", "expected_answer": "2030", "reference": "handbook.txt"},
            {"question": "Who is the owner?", "expected_answer": "Research Operations", "reference": "handbook.txt"},
        ]})
        assert dataset.status_code == 201
        run = client.post(f"/api/v1/evaluations/{dataset.json()['id']}/runs", headers=headers,
                          json={"knowledge_base_id": kb["id"], "top_k": 2})
        assert run.status_code == 201
        assert run.json()["metrics"]["recall_at_k"] == 1.0
        assert run.json()["metrics"]["method"] == "lexical reference match"
        assert run.json()["metrics"]["generation_scores"] == "not run"
        assert client.get("/api/v1/evaluations", headers=other_headers).json() == []
        assert client.post(f"/api/v1/evaluations/{dataset.json()['id']}/runs", headers=other_headers,
                           json={"knowledge_base_id": kb["id"]}).status_code == 404
