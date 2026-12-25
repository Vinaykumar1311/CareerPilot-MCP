from __future__ import annotations

from app.services.agent import AIConfigurationError
from app.services.jsearch import JobAPIError


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["ai_configured"] is False
    assert body["jsearch_configured"] is False


def test_mcp_status_not_configured_and_connect(client):
    status_response = client.get("/api/mcp/status")
    assert status_response.status_code == 200
    body = status_response.json()
    assert body["configured"] is False
    assert body["connected"] is False
    assert body["status"] == "not_configured"

    connect = client.post("/api/mcp/connect")
    assert connect.status_code == 200
    assert connect.json()["status"] == "not_configured"

    logs = client.get("/api/mcp/logs")
    assert logs.status_code == 200
    assert any(item["event"] == "mcp_connect" for item in logs.json())


def test_job_search_without_key_is_unavailable(client):
    response = client.get("/api/jobs/search", params={"skill": "Python", "location": "India"})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "unavailable"
    assert body["results"] == []
    assert "RAPIDAPI_KEY" in body["error"]

    history = client.get("/api/jobs/history").json()
    assert len(history) == 1
    assert history[0]["source"] == "unavailable"
    assert history[0]["result_count"] == 0


def test_job_search_live_then_cached(client, monkeypatch):
    def live_jobs(*args, **kwargs):
        return [
            {
                "title": "Python Developer",
                "company": "Acme",
                "location": "Pune, MH, IN",
                "employment_type": "FULLTIME",
                "description": "Build APIs",
                "apply_link": "https://jobs.example.com/1",
                "source": "live",
            }
        ]

    monkeypatch.setattr("app.services.jsearch.search_jobs", live_jobs)
    first = client.get("/api/jobs/search", params={"skill": "Python", "location": "India"}).json()
    assert first["source"] == "live"
    assert len(first["results"]) == 1
    assert first["results"][0]["title"] == "Python Developer"

    def failing_jobs(*args, **kwargs):
        raise JobAPIError("The live job API could not be reached.")

    monkeypatch.setattr("app.services.jsearch.search_jobs", failing_jobs)
    second = client.get("/api/jobs/search", params={"skill": "Python", "location": "India"}).json()
    assert second["source"] == "cached"
    assert len(second["results"]) == 1
    assert "cached results" in second["error"]


def test_research_flow_history_and_dashboard(client, fake_research):
    response = client.post(
        "/api/research",
        json={"query": "What is the demand for generative AI?", "thread_id": "thread-1"},
    )
    assert response.status_code == 201
    body = response.json()
    assert "example.com/ai-report" in body["answer"]
    assert body["citations"] == ["https://example.com/ai-report"]
    assert body["tool_logs"][0]["tool_name"] == "tavily_search"

    history = client.get("/api/research/history").json()
    assert len(history) == 1
    assert history[0]["query"].startswith("What is the demand")

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["research_count"] == 1
    assert dashboard["recent_research"][0]["id"] == body["id"]
    assert dashboard["mcp"]["status"] == "not_configured"


def test_research_without_key_returns_503(client, monkeypatch):
    async def missing_key(query: str, thread_id: str):
        raise AIConfigurationError("GEMINI_API_KEY is not configured on the server.")

    monkeypatch.setattr("app.api.routes.research.run_research", missing_key)
    response = client.post("/api/research", json={"query": "Cloud computing demand"})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_saved_jobs_crud_and_url_validation(client):
    bad = client.post("/api/saved-jobs", json={"title": "Bad", "apply_link": "javascript:alert(1)"})
    assert bad.status_code == 400

    created = client.post(
        "/api/saved-jobs",
        json={
            "title": "ML Engineer",
            "company": "Acme",
            "location": "Remote",
            "description": "Build models",
            "apply_link": "https://jobs.example.com/ml",
            "source": "live",
        },
    )
    assert created.status_code == 201
    job_id = created.json()["id"]
    listed = client.get("/api/saved-jobs").json()
    assert len(listed) == 1
    assert listed[0]["apply_link"] == "https://jobs.example.com/ml"
    assert client.delete(f"/api/saved-jobs/{job_id}").status_code == 204
    assert client.get("/api/saved-jobs").json() == []


def test_jobs_search_validation(client):
    response = client.get("/api/jobs/search", params={"skill": ""})
    assert response.status_code == 422
