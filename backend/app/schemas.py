from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ResearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)
    thread_id: str = Field(default="default", max_length=80)


class ResearchOut(OrmModel):
    id: int
    thread_id: str
    query: str
    answer: str
    citations: list[str] = []
    tool_logs: list[dict] = []
    created_at: datetime


class ToolInfo(BaseModel):
    name: str
    description: str = ""
    source: str = "mcp"


class MCPStatus(BaseModel):
    configured: bool
    connected: bool
    status: str
    servers: list[str] = []
    tools: list[ToolInfo] = []
    error: str = ""


class JobOut(BaseModel):
    title: str
    company: str = ""
    location: str = ""
    employment_type: str = ""
    description: str = ""
    apply_link: str = ""
    source: str = "live"


class JobSearchResponse(BaseModel):
    source: str
    results: list[JobOut] = []
    error: str = ""
    skill: str = ""
    location: str = ""


class JobSearchHistoryItem(OrmModel):
    id: int
    skill: str
    location: str
    employment_type: str
    experience_level: str
    source: str
    result_count: int = 0
    created_at: datetime


class SavedJobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    company: str = ""
    location: str = ""
    employment_type: str = ""
    description: str = ""
    apply_link: str = Field(min_length=1)
    source: str = "live"


class SavedJobOut(OrmModel):
    id: int
    title: str
    company: str
    location: str
    employment_type: str
    description: str
    apply_link: str
    source: str
    saved_at: datetime


class TrendItem(BaseModel):
    skill: str
    count: int


class DashboardOut(BaseModel):
    research_count: int
    job_search_count: int
    saved_jobs: int
    recent_research: list[ResearchOut] = []
    recent_searches: list[dict] = []
    trending_skills: list[TrendItem] = []
    mcp: MCPStatus
