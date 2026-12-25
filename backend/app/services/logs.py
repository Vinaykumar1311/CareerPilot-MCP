from __future__ import annotations

from app.database import SessionLocal
from app.models import ToolLog


def add_log(event: str, tool_name: str = "", status: str = "ok", detail: str = "") -> dict:
    row = ToolLog(event=event, tool_name=tool_name, status=status, detail=detail[:4000])
    db = SessionLocal()
    try:
        db.add(row)
        db.commit()
        db.refresh(row)
        return {
            "id": row.id,
            "event": row.event,
            "tool_name": row.tool_name,
            "status": row.status,
            "detail": row.detail,
            "created_at": row.created_at.isoformat() if row.created_at else "",
        }
    finally:
        db.close()
