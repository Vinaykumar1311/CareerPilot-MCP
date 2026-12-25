from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="careerpilot-test-"))
os.environ["CAREERPILOT_DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["GEMINI_API_KEY"] = ""
os.environ["TAVILY_API_KEY"] = ""
os.environ["RAPIDAPI_KEY"] = ""
os.environ["MCP_SERVERS_JSON"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.mcp_manager import mcp_manager  # noqa: E402


@pytest.fixture(autouse=True)
def reset_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    mcp_manager.reset()
    yield
    mcp_manager.reset()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_research(monkeypatch):
    async def runner(query: str, thread_id: str) -> dict:
        return {
            "answer": (
                f"Research answer for: {query}\n\n"
                "Generative AI demand is growing. Source: https://example.com/ai-report"
            ),
            "citations": ["https://example.com/ai-report"],
            "tool_logs": [
                {"event": "tool_end", "tool_name": "tavily_search", "status": "ok", "detail": "search complete"}
            ],
        }

    monkeypatch.setattr("app.api.routes.research.run_research", runner)
    return True
