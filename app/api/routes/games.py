"""Game management routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import get_current_player
from app.models.api import (
    CreateGameRequest,
    GameResponse,
    GameListResponse,
    GameSummary,
    TrackerResponse,
    AdvanceGameRequest,
    AdvanceGameResponse,
    EventResponse,
    IncrementListResponse,
    IncrementResponse,
    AcknowledgeRequest,
    AcknowledgeResponse
)
from app.models.domain import Player, GameStatus
from app.services.game_service import game_service

router = APIRouter(prefix="/games", tags=["Games", "Gameplay"])


@router.post("", response_model=GameResponse, status_code=status.HTTP_201_CREATED)
async def create_game(
    request: CreateGameRequest,
    current_player: Player = Depends(get_current_player)
):
    """
    Create a new game instance for the authenticated player.
    
    - **game_name**: Name for your game (1-100 characters)
    - **step_length**: Length of each game step (default: 1.0)
    - **max_steps_per_request**: Maximum steps per advance (default: 100, max: 1000)
    """
    game = game_service.create_game(
        player_id=current_player.player_id,
        game_name=request.game_name,
        step_length=request.step_length,
        max_steps_per_request=request.max_steps_per_request
    )
    
    return GameResponse(
        game_id=game.game_id,
        player_id=game.player_id,
        game_name=game.game_name,
        step_length=game.step_length,
        max_steps_per_request=game.max_steps_per_request,
        current_increment=game.current_increment,
        total_steps_executed=game.total_steps_executed,
        status=game.status.value,
        created_at=game.created_at,
        last_played_at=game.last_played_at,
        current_tracker=TrackerResponse(total_points=game.current_tracker.total_points)
    )


@router.get("", response_model=GameListResponse)
async def list_games(
    current_player: Player = Depends(get_current_player),
    status: Optional[GameStatus] = Query(None, description="Filter by game status"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    """
    List all games for the authenticated player.
    
    Supports filtering by status and pagination.
    """
    games, total = game_service.list_games(
        player_id=current_player.player_id,
        status=status,
        limit=limit,
        offset=offset
    )
    
    return GameListResponse(
        total=total,
        games=[
            GameSummary(
                game_id=game.game_id,
                game_name=game.game_name,
                current_increment=game.current_increment,
                status=game.status.value,
                created_at=game.created_at,
                last_played_at=game.last_played_at
            )
            for game in games
        ]
    )


@router.get("/{game_id}", response_model=GameResponse)
async def get_game(
    game_id: UUID,
    current_player: Player = Depends(get_current_player)
):
    """
    Get detailed information about a specific game.
    
    Only the game owner can access this endpoint.
    """
    game = game_service.get_game(game_id, current_player.player_id)
    
    return GameResponse(
        game_id=game.game_id,
        player_id=game.player_id,
        game_name=game.game_name,
        step_length=game.step_length,
        max_steps_per_request=game.max_steps_per_request,
        current_increment=game.current_increment,
        total_steps_executed=game.total_steps_executed,
        status=game.status.value,
        created_at=game.created_at,
        last_played_at=game.last_played_at,
        current_tracker=TrackerResponse(total_points=game.current_tracker.total_points)
    )


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_game(
    game_id: UUID,
    current_player: Player = Depends(get_current_player)
):
    """
    Delete (archive) a game.
    
    Only the game owner can delete the game.
    """
    game_service.delete_game(game_id, current_player.player_id)


@router.post("/{game_id}/advance", response_model=AdvanceGameResponse)
async def advance_game(
    game_id: UUID,
    request: AdvanceGameRequest,
    current_player: Player = Depends(get_current_player)
):
    """
    Advance the game by executing a number of steps.
    
    This is the primary gameplay endpoint. It uses an increment-based watermark system:
    - Client must provide the last acknowledged increment number in `from_increment`
    - Server validates continuity before processing
    - Returns a new increment with events and tracker snapshot
    - Client acknowledges by using the new increment number in the next request
    
    **Concurrency Handling:**
    - Returns 409 Conflict if increment number doesn't match (stale request)
    - Returns 423 Locked if game is being processed by another request
    - Supports request deduplication via optional `request_id`
    
    **Parameters:**
    - **steps**: Number of steps to execute (1 to max_steps_per_request)
    - **from_increment**: Last increment number you acknowledged
    - **request_id**: Optional ID for request deduplication
    """
    increment = game_service.advance_game(
        game_id=game_id,
        player_id=current_player.player_id,
        steps=request.steps,
        from_increment=request.from_increment,
        request_id=request.request_id
    )
    
    return AdvanceGameResponse(
        game_id=increment.game_id,
        increment_number=increment.increment_number,
        steps_executed=increment.steps_executed,
        step_length=increment.step_length,
        events=[
            EventResponse(
                event_type=event.event_type,
                step_number=event.step_number,
                data=event.data,
                timestamp=event.timestamp
            )
            for event in increment.events
        ],
        tracker=TrackerResponse(total_points=increment.tracker_snapshot.total_points),
        total_steps_executed=increment.total_steps_executed,
        timestamp=increment.timestamp
    )


@router.get("/{game_id}/increments", response_model=IncrementListResponse)
async def get_increments(
    game_id: UUID,
    current_player: Player = Depends(get_current_player),
    from_increment: Optional[int] = Query(None, ge=0, description="Start from this increment"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of increments")
):
    """
    Get unacknowledged increments for recovery purposes.
    
    Use this endpoint if the client loses data or needs to resync game state.
    Returns increments that haven't been explicitly acknowledged yet.
    """
    increments, current_increment = game_service.get_increments(
        game_id=game_id,
        player_id=current_player.player_id,
        from_increment=from_increment,
        limit=limit
    )
    
    return IncrementListResponse(
        game_id=game_id,
        current_increment=current_increment,
        increments=[
            IncrementResponse(
                increment_number=inc.increment_number,
                steps_executed=inc.steps_executed,
                events=[
                    EventResponse(
                        event_type=event.event_type,
                        step_number=event.step_number,
                        data=event.data,
                        timestamp=event.timestamp
                    )
                    for event in inc.events
                ],
                tracker=TrackerResponse(total_points=inc.tracker_snapshot.total_points),
                timestamp=inc.timestamp
            )
            for inc in increments
        ]
    )


@router.post("/{game_id}/acknowledge", response_model=AcknowledgeResponse)
async def acknowledge_increments(
    game_id: UUID,
    request: AcknowledgeRequest,
    current_player: Player = Depends(get_current_player)
):
    """
    Explicitly acknowledge receipt of increments up to a certain number.
    
    This is an alternative to implicit acknowledgment via `from_increment` in the advance endpoint.
    The server will delete all increments up to (and including) the specified number.
    """
    deleted_count = game_service.acknowledge_increments(
        game_id=game_id,
        player_id=current_player.player_id,
        up_to_increment=request.up_to_increment
    )
    
    return AcknowledgeResponse(
        acknowledged=request.up_to_increment,
        increments_deleted=deleted_count
    )
