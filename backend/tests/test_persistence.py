from __future__ import annotations

from sqlalchemy import create_engine, text

from app import database


def test_sqlite_file_persists_saved_jobs_and_research(client, fake_research):
    assert (
        client.post(
            "/api/saved-jobs",
            json={"title": "Persisted role", "company": "Acme", "apply_link": "https://jobs.example.com/persisted"},
        ).status_code
        == 201
    )
    assert client.post("/api/research", json={"query": "Persisted research question"}).status_code == 201

    database.engine.dispose()
    fresh_engine = create_engine(database.engine.url, future=True)
    try:
        with fresh_engine.connect() as connection:
            jobs = connection.execute(text("SELECT COUNT(*) FROM saved_jobs WHERE title = 'Persisted role'")).scalar_one()
            research = connection.execute(text("SELECT COUNT(*) FROM research_records")).scalar_one()
    finally:
        fresh_engine.dispose()
    assert jobs == 1
    assert research == 1


def test_cors_allows_local_origin_and_rejects_unknown(client):
    allowed = client.get("/api/health", headers={"Origin": "http://127.0.0.1:5175"})
    assert allowed.headers.get("access-control-allow-origin") == "http://127.0.0.1:5175"
    blocked = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert blocked.headers.get("access-control-allow-origin") is None
