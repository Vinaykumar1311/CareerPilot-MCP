from __future__ import annotations

import json
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import JobSearch, SavedJob
from app.schemas import JobSearchHistoryItem, JobSearchResponse, SavedJobCreate, SavedJobOut
from app.services.jsearch import search_and_cache

router = APIRouter(tags=["jobs"])


@router.get("/jobs/search", response_model=JobSearchResponse)
def jobs_search(
    skill: str = Query(min_length=1, max_length=160),
    location: str = Query(default="India", max_length=160),
    employment_type: str = Query(default="", max_length=80),
    experience_level: str = Query(default="", max_length=80),
    db: Session = Depends(get_db),
):
    source, results, error = search_and_cache(db, skill, location, employment_type, experience_level)
    return JobSearchResponse(
        source=source,
        results=results,
        error=error,
        skill=skill.strip(),
        location=location.strip(),
    )


@router.get("/jobs/history", response_model=list[JobSearchHistoryItem])
def jobs_history(db: Session = Depends(get_db)):
    rows = db.query(JobSearch).order_by(JobSearch.created_at.desc()).limit(40).all()
    items: list[JobSearchHistoryItem] = []
    for row in rows:
        try:
            result_count = len(json.loads(row.results_json or "[]"))
        except json.JSONDecodeError:
            result_count = 0
        items.append(
            JobSearchHistoryItem(
                id=row.id,
                skill=row.skill,
                location=row.location,
                employment_type=row.employment_type,
                experience_level=row.experience_level,
                source=row.source,
                result_count=result_count,
                created_at=row.created_at,
            )
        )
    return items


def _valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


@router.get("/saved-jobs", response_model=list[SavedJobOut])
def list_saved_jobs(db: Session = Depends(get_db)):
    return db.query(SavedJob).order_by(SavedJob.saved_at.desc()).all()


@router.post("/saved-jobs", response_model=SavedJobOut, status_code=status.HTTP_201_CREATED)
def save_job(payload: SavedJobCreate, db: Session = Depends(get_db)):
    if not _valid_http_url(payload.apply_link):
        raise HTTPException(status_code=400, detail="apply_link must be a valid http or https URL.")
    job = SavedJob(
        title=payload.title.strip(),
        company=payload.company.strip(),
        location=payload.location.strip(),
        employment_type=payload.employment_type.strip(),
        description=payload.description.strip(),
        apply_link=payload.apply_link.strip(),
        source=payload.source if payload.source in {"live", "cached", "unavailable"} else "live",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.delete("/saved-jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_job(job_id: int, db: Session = Depends(get_db)):
    job = db.get(SavedJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Saved job not found.")
    db.delete(job)
    db.commit()
