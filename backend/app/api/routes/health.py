from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "ai_configured": bool(settings.gemini_api_key),
        "tavily_configured": bool(settings.tavily_api_key),
        "jsearch_configured": bool(settings.rapidapi_key),
    }
