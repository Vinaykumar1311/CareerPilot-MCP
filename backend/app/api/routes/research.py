from __future__ import annotations

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ResearchRecord
from app.schemas import ResearchOut, ResearchRequest
from app.services.agent import AIConfigurationError, run_research

logger = logging.getLogger(__name__)

router = APIRouter(tags=["research"])


def research_out(record: ResearchRecord) -> ResearchOut:
    try:
        citations = json.loads(record.citations_json or "[]")
    except json.JSONDecodeError:
        citations = []
    try:
        tool_logs = json.loads(record.tool_logs_json or "[]")
    except json.JSONDecodeError:
        tool_logs = []
    return ResearchOut(
        id=record.id,
        thread_id=record.thread_id,
        query=record.query,
        answer=record.answer,
        citations=citations,
        tool_logs=tool_logs,
        created_at=record.created_at,
    )


@router.post("/research", response_model=ResearchOut, status_code=status.HTTP_201_CREATED)
async def create_research(payload: ResearchRequest, db: Session = Depends(get_db)):
    try:
        result = await run_research(payload.query.strip(), payload.thread_id.strip() or "default")
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Research agent failed")
        raise HTTPException(status_code=502, detail="The research agent could not complete the request.") from exc
    answer = str(result.get("answer", "")).strip()
    if not answer:
        raise HTTPException(status_code=502, detail="The research agent returned an empty answer.")
    record = ResearchRecord(
        thread_id=payload.thread_id.strip() or "default",
        query=payload.query.strip(),
        answer=answer,
        citations_json=json.dumps(result.get("citations", [])),
        tool_logs_json=json.dumps(result.get("tool_logs", [])),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return research_out(record)


@router.get("/research/history", response_model=list[ResearchOut])
def research_history(db: Session = Depends(get_db)):
    rows = db.query(ResearchRecord).order_by(ResearchRecord.created_at.desc()).limit(50).all()
    return [research_out(row) for row in rows]


@router.delete("/research/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_research(record_id: int, db: Session = Depends(get_db)):
    record = db.get(ResearchRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research record not found.")
    db.delete(record)
    db.commit()
