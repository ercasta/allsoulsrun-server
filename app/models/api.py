"""API models - request and response schemas."""
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ============================================================================
# Request Models
# ============================================================================

class RegisterRequest(BaseModel):
    """Request schema for player registration."""
    
    username: str = Field(min_length=3, max_length=50, description="Unique username")
    email: EmailStr = Field(description="Player's email address")
    password: str = Field(min_length=8, description="Account password (min 8 characters)")


class LoginRequest(BaseModel):
    """Request schema for player login."""
    
    username: str = Field(description="Player's username")
    password: str = Field(description="Player's password")


class CreateGameRequest(BaseModel):
    """Request schema for creating a new game."""
    
    game_name: str = Field(min_length=1, max_length=100, description="Name for the game instance")
    step_length: float = Field(gt=0, default=1.0, description="Length of each game step")
    max_steps_per_request: int = Field(ge=1, le=1000, default=100, description="Maximum steps per advance request")


class AdvanceGameRequest(BaseModel):
    """Request schema for advancing a game."""
    
    steps: int = Field(ge=1, description="Number of steps to execute")
    from_increment: int = Field(ge=0, description="Last increment number acknowledged by client")
    request_id: str | None = Field(None, description="Optional client-generated ID for deduplication")


class AcknowledgeRequest(BaseModel):
    """Request schema for acknowledging increments."""
    
    up_to_increment: int = Field(ge=0, description="Acknowledge all increments up to this number")


# ============================================================================
# Response Models
# ============================================================================

class AuthResponse(BaseModel):
    """Response schema for authentication."""
    
    access_token: str = Field(description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(description="Token expiration time in seconds")


class TrackerResponse(BaseModel):
    """Response schema for tracker data."""
    
    total_points: int = Field(description="Cumulative points earned in the game")


class EventResponse(BaseModel):
    """Response schema for game events."""
    
    event_type: str = Field(description="Type of event")
    step_number: int = Field(description="Absolute step number when event occurred")
    data: dict[str, Any] = Field(description="Event-specific payload")
    timestamp: datetime = Field(description="When the event occurred")


class PlayerResponse(BaseModel):
    """Response schema for player data."""
    
    player_id: UUID = Field(description="Unique player identifier")
    username: str = Field(description="Player's username")
    email: str = Field(description="Player's email address")
    created_at: datetime = Field(description="Account creation timestamp")
    active_games: int = Field(default=0, description="Number of active games")


class GameResponse(BaseModel):
    """Response schema for detailed game data."""
    
    game_id: UUID = Field(description="Unique game identifier")
    player_id: UUID = Field(description="Owner of the game")
    game_name: str = Field(description="Player-assigned name")
    step_length: float = Field(description="Length of each step")
    max_steps_per_request: int = Field(description="Maximum steps per request")
    current_increment: int = Field(description="Current increment number")
    total_steps_executed: int = Field(description="Total steps executed")
    status: str = Field(description="Current game status")
    created_at: datetime = Field(description="Game creation timestamp")
    last_played_at: datetime | None = Field(description="Last time game was advanced")
    current_tracker: TrackerResponse = Field(description="Current tracker state")


class AdvanceGameResponse(BaseModel):
    """Response schema for advance game operation."""
    
    game_id: UUID = Field(description="Game identifier")
    increment_number: int = Field(description="New increment number")
    steps_executed: int = Field(description="Number of steps executed")
    step_length: float = Field(description="Step length used")
    events: list[EventResponse] = Field(description="Events generated during execution")
    tracker: TrackerResponse = Field(description="Updated tracker state")
    total_steps_executed: int = Field(description="Cumulative total steps")
    timestamp: datetime = Field(description="When this increment was created")


class IncrementResponse(BaseModel):
    """Response schema for increment data."""
    
    increment_number: int = Field(description="Increment number")
    steps_executed: int = Field(description="Steps executed in this increment")
    events: list[EventResponse] = Field(description="Events from this increment")
    tracker: TrackerResponse = Field(description="Tracker state after this increment")
    timestamp: datetime = Field(description="When increment was created")


class IncrementListResponse(BaseModel):
    """Response schema for list of increments."""
    
    game_id: UUID = Field(description="Game identifier")
    current_increment: int = Field(description="Current increment number")
    increments: list[IncrementResponse] = Field(description="List of increments")


class GameSummary(BaseModel):
    """Summary of a game for list views."""
    
    game_id: UUID
    game_name: str
    current_increment: int
    status: str
    created_at: datetime
    last_played_at: datetime | None


class GameListResponse(BaseModel):
    """Response schema for game list."""
    
    total: int = Field(description="Total number of games")
    games: list[GameSummary] = Field(description="List of game summaries")


class AcknowledgeResponse(BaseModel):
    """Response schema for acknowledge operation."""
    
    acknowledged: int = Field(description="Increment number acknowledged")
    increments_deleted: int = Field(description="Number of increments deleted")


class HealthResponse(BaseModel):
    """Response schema for health check."""
    
    status: str = Field(description="Health status")
    version: str = Field(description="API version")
    timestamp: datetime = Field(description="Current server time")


class StatusResponse(BaseModel):
    """Response schema for server status."""
    
    active_games: int = Field(description="Number of active games")
    total_players: int = Field(description="Total registered players")
    server_uptime_seconds: int = Field(description="Server uptime in seconds")


class ErrorResponse(BaseModel):
    """Response schema for errors."""
    
    detail: str = Field(description="Error message")
    error_code: str | None = Field(None, description="Machine-readable error code")
    timestamp: datetime | None = Field(None, description="Error timestamp")
