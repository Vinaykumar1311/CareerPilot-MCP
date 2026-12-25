from __future__ import annotations

import json
from collections import Counter

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.routes.research import research_out
from app.models import JobSearch, ResearchRecord, SavedJob
from app.schemas import DashboardOut, TrendItem
from app.services.mcp_manager import mcp_manager


def build_dashboard(db: Session) -> DashboardOut:
    research_count = db.query(func.count(ResearchRecord.id)).scalar() or 0
    job_search_count = db.query(func.count(JobSearch.id)).scalar() or 0
    saved_jobs = db.query(func.count(SavedJob.id)).scalar() or 0
    recent_research = db.query(ResearchRecord).order_by(ResearchRecord.created_at.desc()).limit(6).all()

    search_rows = db.query(JobSearch).all()
    skill_counter = Counter()
    for row in search_rows:
        if row.skill.strip():
            skill_counter[row.skill.strip().lower()] += 1
    trending = [TrendItem(skill=skill, count=count) for skill, count in skill_counter.most_common(8)]

    recent_searches = []
    for row in sorted(search_rows, key=lambda item: item.created_at, reverse=True)[:6]:
        try:
            count = len(json.loads(row.results_json or "[]"))
        except json.JSONDecodeError:
            count = 0
        recent_searches.append(
            {
                "id": row.id,
                "skill": row.skill,
                "location": row.location,
                "source": row.source,
                "result_count": count,
                "created_at": row.created_at,
            }
        )

    return DashboardOut(
        research_count=research_count,
        job_search_count=job_search_count,
        saved_jobs=saved_jobs,
        recent_research=[research_out(row) for row in recent_research],
        recent_searches=recent_searches,
        trending_skills=trending,
        mcp=mcp_manager.snapshot(),
    )
