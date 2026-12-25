from __future__ import annotations

import json

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import JobSearch

JSEARCH_URL = "https://jsearch.p.rapidapi.com/search-v2"


class JobConfigurationError(RuntimeError):
    pass


class JobAPIError(RuntimeError):
    pass


def _normalize_job(job: dict) -> dict:
    location_parts = [
        job.get("job_city"),
        job.get("job_state"),
        job.get("job_country"),
    ]
    return {
        "title": job.get("job_title") or "Untitled role",
        "company": job.get("employer_name") or "",
        "location": ", ".join(part for part in location_parts if part),
        "employment_type": job.get("job_employment_type") or "",
        "description": (job.get("job_description") or "")[:1200],
        "apply_link": job.get("job_apply_link") or "",
        "source": "live",
    }


def search_jobs(
    skill: str,
    location: str,
    employment_type: str = "",
    experience_level: str = "",
) -> list[dict]:
    settings = get_settings()
    if not settings.rapidapi_key:
        raise JobConfigurationError("RAPIDAPI_KEY is not configured on the server.")
    headers = {
        "x-rapidapi-key": settings.rapidapi_key,
        "x-rapidapi-host": "jsearch.p.rapidapi.com",
    }
    params: dict[str, str] = {
        "query": f"{skill} in {location}",
        "page": "1",
        "country": settings.jsearch_country,
    }
    if employment_type.strip():
        params["employment_types"] = employment_type.strip().upper()
    if experience_level.strip():
        params["job_requirements"] = experience_level.strip()
    try:
        response = httpx.get(JSEARCH_URL, headers=headers, params=params, timeout=20.0)
        response.raise_for_status()
        data = response.json()
    except Exception as exc:
        raise JobAPIError("The live job API could not be reached.") from exc
    if isinstance(data, dict):
        nested = data.get("data")
        if isinstance(nested, dict):
            rows = nested.get("jobs") or nested.get("data") or []
        elif isinstance(nested, list):
            rows = nested
        else:
            rows = data.get("jobs") or []
    else:
        rows = data or []
    return [_normalize_job(job) for job in rows if isinstance(job, dict)]


def _latest_cache(db: Session, skill: str, location: str, employment_type: str, experience_level: str) -> JobSearch | None:
    return (
        db.query(JobSearch)
        .filter(
            JobSearch.skill == skill,
            JobSearch.location == location,
            JobSearch.employment_type == employment_type,
            JobSearch.experience_level == experience_level,
            JobSearch.source == "live",
        )
        .order_by(JobSearch.created_at.desc())
        .first()
    )


def search_and_cache(
    db: Session,
    skill: str,
    location: str,
    employment_type: str = "",
    experience_level: str = "",
) -> tuple[str, list[dict], str]:
    skill = skill.strip()
    location = location.strip() or "India"
    employment_type = employment_type.strip()
    experience_level = experience_level.strip()
    try:
        results = search_jobs(skill, location, employment_type, experience_level)
        record = JobSearch(
            skill=skill,
            location=location,
            employment_type=employment_type,
            experience_level=experience_level,
            source="live",
            results_json=json.dumps(results),
        )
        db.add(record)
        db.commit()
        return "live", results, ""
    except (JobConfigurationError, JobAPIError) as exc:
        message = str(exc)
        cached = _latest_cache(db, skill, location, employment_type, experience_level)
        if cached is not None:
            try:
                results = json.loads(cached.results_json or "[]")
            except json.JSONDecodeError:
                results = []
            return "cached", results, f"Live results are unavailable. Showing cached results. {message}"
        record = JobSearch(
            skill=skill,
            location=location,
            employment_type=employment_type,
            experience_level=experience_level,
            source="unavailable",
            error=message,
        )
        db.add(record)
        db.commit()
        return "unavailable", [], message
