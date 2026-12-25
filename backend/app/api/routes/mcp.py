from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ToolLog
from app.schemas import MCPStatus
from app.services.mcp_manager import mcp_manager

router = APIRouter(tags=["mcp"])


@router.get("/mcp/status", response_model=MCPStatus)
def mcp_status():
    return mcp_manager.snapshot()


@router.post("/mcp/connect", response_model=MCPStatus)
async def mcp_connect():
    return await mcp_manager.connect()


@router.get("/mcp/logs")
def mcp_logs(limit: int = 50, db: Session = Depends(get_db)):
    rows = db.query(ToolLog).order_by(ToolLog.created_at.desc()).limit(max(1, min(limit, 200))).all()
    return [
        {
            "id": row.id,
            "event": row.event,
            "tool_name": row.tool_name,
            "status": row.status,
            "detail": row.detail,
            "created_at": row.created_at,
        }
        for row in rows
    ]
