"""Health check and status routes."""
from datetime import datetime

from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_player
from app.core.config import get_settings
from app.data.storage import storage
from app.models.api import HealthResponse, StatusResponse
from app.models.domain import Player

router = APIRouter(tags=["Health"])

settings = get_settings()

# Track server start time
server_start_time = datetime.utcnow()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint (no authentication required).
    
    Returns basic server health status.
    """
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        timestamp=datetime.utcnow()
    )


@router.get("/status", response_model=StatusResponse)
async def server_status(
    current_player: Player = Depends(get_current_player)
):
    """
    Get server statistics (requires authentication).
    
    Returns current server metrics including active games and player count.
    """
    uptime = (datetime.utcnow() - server_start_time).total_seconds()
    
    return StatusResponse(
        active_games=storage.count_active_games(),
        total_players=storage.count_total_players(),
        server_uptime_seconds=int(uptime)
    )
