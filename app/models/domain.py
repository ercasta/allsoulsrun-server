"""Domain models - internal business logic representations."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID


class GameStatus(str, Enum):
    """Enum for game status."""
    
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


@dataclass
class Tracker:
    """Tracks cumulative statistics for a game."""
    
    total_points: int = 0
    
    def copy(self) -> "Tracker":
        """Create a copy of the tracker."""
        return Tracker(total_points=self.total_points)


@dataclass
class Event:
    """Represents a single event that occurred during step execution."""
    
    event_id: UUID
    event_type: str
    step_number: int
    data: dict[str, Any]
    timestamp: datetime


@dataclass
class Increment:
    """Represents a single 'go on' operation and its results."""
    
    increment_number: int
    game_id: UUID
    steps_executed: int
    step_length: float
    events: list[Event]
    tracker_snapshot: Tracker
    total_steps_executed: int  # Cumulative total at this increment
    timestamp: datetime
    acknowledged: bool = False


@dataclass
class Game:
    """Represents a game instance for a player."""
    
    game_id: UUID
    player_id: UUID
    game_name: str
    step_length: float
    max_steps_per_request: int
    current_increment: int
    total_steps_executed: int
    status: GameStatus
    created_at: datetime
    last_played_at: datetime | None
    current_tracker: Tracker


@dataclass
class Player:
    """Represents a player/user of the system."""
    
    player_id: UUID
    username: str
    email: str
    hashed_password: str
    created_at: datetime
    is_active: bool = True


@dataclass
class GameState:
    """Internal state management for active games."""
    
    game: Game
    increments: dict[int, Increment] = field(default_factory=dict)
    processing_lock: bool = False
    processing_request_id: str | None = None
    processing_started_at: datetime | None = None
    recent_request_ids: set[str] = field(default_factory=set)
