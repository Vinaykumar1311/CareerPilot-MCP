from __future__ import annotations

import json
import re
from typing import Any

from app.config import get_settings
from app.services import jsearch
from app.services.logs import add_log
from app.services.mcp_manager import mcp_manager
from app.services.retry import call_with_retry_async


class AIConfigurationError(RuntimeError):
    pass


SYSTEM_PROMPT = (
    "You are a Skill-to-Career Mapping assistant that helps students understand skill demand "
    "and find matching job opportunities. Use the available search tools for industry demand, "
    "salary insights, career trends, and live job listings. Present results in clean sections. "
    "Always include source links for external research and application links for jobs. "
    "Do not invent job listings or statistics."
)


def _normalize_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(part for part in parts if part).strip()
    return str(content or "").strip()


def _extract_urls(text: str) -> list[str]:
    seen: list[str] = []
    for url in re.findall(r"https?://[^\s)\]>\"']+", text or ""):
        cleaned = url.rstrip(".,;")
        if cleaned not in seen:
            seen.append(cleaned)
    return seen


def _build_local_tools() -> list[Any]:
    from langchain.tools import tool

    @tool
    def skill_search_jobs(skill: str, location: str, employment_type: str = "", experience_level: str = "") -> str:
        """Search live job listings with the JSearch API for a skill and location."""
        try:
            results = jsearch.search_jobs(skill, location, employment_type, experience_level)
        except Exception as exc:
            return json.dumps({"source": "unavailable", "error": str(exc), "results": []})
        return json.dumps({"source": "live", "results": results[:10]})

    tools: list[Any] = [skill_search_jobs]
    settings = get_settings()
    if settings.tavily_api_key:
        from langchain_tavily import TavilySearch

        tools.append(
            TavilySearch(
                max_results=5,
                search_depth="advanced",
                tavily_api_key=settings.tavily_api_key,
            )
        )
    return tools


def _make_callback(events: list[dict]):
    from langchain_core.callbacks import BaseCallbackHandler

    class ToolLogger(BaseCallbackHandler):
        def __init__(self) -> None:
            super().__init__()
            self.last_name = "tool"

        def on_tool_start(self, serialized: dict, input_str: str, **kwargs) -> None:
            name = (serialized or {}).get("name") or (serialized or {}).get("id") or "tool"
            self.last_name = str(name)
            events.append(add_log("tool_start", self.last_name, "running", str(input_str)[:2000]))

        def on_tool_end(self, output: Any, **kwargs) -> None:
            events.append(add_log("tool_end", self.last_name, "ok", str(output)[:2000]))

        def on_tool_error(self, error: Exception, **kwargs) -> None:
            events.append(add_log("tool_error", self.last_name, "error", str(error)[:2000]))

    return ToolLogger()


async def run_research(query: str, thread_id: str) -> dict:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise AIConfigurationError("GEMINI_API_KEY is not configured on the server.")

    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model

    mcp_tools = await mcp_manager.ensure_tools()
    local_tools = _build_local_tools()
    events: list[dict] = []
    callback = _make_callback(events)
    model = init_chat_model(
        f"google_genai:{settings.gemini_model}",
        api_key=settings.gemini_api_key,
        max_retries=3,  # SDK retries only transient 429/5xx responses.
    )
    agent = create_agent(
        model=model,
        tools=local_tools + list(mcp_tools),
        system_prompt=SYSTEM_PROMPT,
    )
    # This agent has no checkpointer, so a full retry cannot duplicate saved state.
    response = await call_with_retry_async(
        lambda: agent.ainvoke(
            {"messages": [{"role": "user", "content": query}]},
            config={"callbacks": [callback]},
        ),
        max_attempts=3,
    )
    messages = response.get("messages", []) if isinstance(response, dict) else []
    answer = _normalize_content(messages[-1].content if messages else "")
    citations = _extract_urls(answer)
    if not citations:
        for event in events:
            if event.get("event") == "tool_end":
                for url in _extract_urls(event.get("detail", "")):
                    if url not in citations:
                        citations.append(url)
    return {
        "answer": answer,
        "citations": citations[:25],
        "tool_logs": events,
    }
