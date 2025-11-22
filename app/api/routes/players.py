"""Player routes."""
from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_player
from app.models.api import PlayerResponse
from app.models.domain import Player
from app.services.player_service import player_service

router = APIRouter(prefix="/players", tags=["Players"])


@router.get("/me", response_model=PlayerResponse)
async def get_current_player_info(
    current_player: Player = Depends(get_current_player)
):
    """
    Get information about the currently authenticated player.
    
    Requires authentication via JWT token in Authorization header.
    """
    active_games_count = player_service.count_active_games(current_player.player_id)
    
    return PlayerResponse(
        player_id=current_player.player_id,
        username=current_player.username,
        email=current_player.email,
        created_at=current_player.created_at,
        active_games=active_games_count
    )
