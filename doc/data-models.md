# Data Models

## Overview

This document describes the core data models used throughout the application, including both domain models (internal representation) and API models (request/response schemas).

---

## Domain Models

These models represent the internal state and business logic of the application.

### Player

Represents a player/user of the system.

```python
class Player:
    player_id: UUID
    username: str
    email: str
    hashed_password: str
    created_at: datetime
    is_active: bool = True
```

**Fields:**
- `player_id`: Unique identifier for the player
- `username`: Unique username (3-50 characters)
- `email`: Unique email address
- `hashed_password`: Bcrypt hashed password (never exposed via API)
- `created_at`: Account creation timestamp
- `is_active`: Whether the account is active

---

### Game

Represents a game instance for a player.

```python
class Game:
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
```

**Fields:**
- `game_id`: Unique identifier for the game
- `player_id`: Owner of the game
- `game_name`: Player-assigned name for the game
- `step_length`: Length of each step (game-specific unit)
- `max_steps_per_request`: Maximum steps allowed in a single advance request
- `current_increment`: Current increment number (watermark)
- `total_steps_executed`: Total number of steps executed across all increments
- `status`: Current game status (see GameStatus enum)
- `created_at`: Game creation timestamp
- `last_played_at`: Last time the game was advanced
- `current_tracker`: Current cumulative tracker state

**GameStatus Enum:**
```python
class GameStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"
```

---

### Increment

Represents a single "go on" operation and its results.

```python
class Increment:
    increment_number: int
    game_id: UUID
    steps_executed: int
    step_length: float
    events: list[Event]
    tracker_snapshot: Tracker
    total_steps_executed: int  # Cumulative total at this increment
    timestamp: datetime
    acknowledged: bool = False
```

**Fields:**
- `increment_number`: Sequential number for this increment
- `game_id`: Reference to the parent game
- `steps_executed`: Number of steps executed in this increment
- `step_length`: Step length used for this increment
- `events`: List of events generated during these steps
- `tracker_snapshot`: Tracker state after this increment
- `total_steps_executed`: Cumulative total steps up to and including this increment
- `timestamp`: When this increment was created
- `acknowledged`: Whether the client has acknowledged receipt

**Purpose:**
- Each increment represents one "chunk" of game progress
- Increments are stored until acknowledged by the client
- Allows recovery if HTTP response is lost
- Enables watermark-based memory management

---

### Event

Represents a single event that occurred during step execution.

```python
class Event:
    event_id: UUID
    event_type: str
    step_number: int  # Absolute step number in the game
    data: dict[str, Any]
    timestamp: datetime
```

**Fields:**
- `event_id`: Unique identifier for the event
- `event_type`: Type of event (e.g., "points_earned", "milestone_reached")
- `step_number`: The absolute step number when this event occurred
- `data`: Event-specific payload (flexible JSON structure)
- `timestamp`: When the event occurred

**Example Event Types:**
- `points_earned`: Player earned points
- `milestone_reached`: Player reached a significant milestone
- `step_completed`: A step was completed (optional, for debugging)

**Example Event Data:**
```json
{
  "event_type": "points_earned",
  "step_number": 524,
  "data": {
    "points": 5,
    "reason": "distance_covered"
  }
}
```

---

### Tracker

Tracks cumulative statistics for a game.

```python
class Tracker:
    total_points: int = 0
    # Future fields can be added here:
    # total_distance: float = 0.0
    # items_collected: int = 0
    # achievements_unlocked: list[str] = []
```

**Fields:**
- `total_points`: Cumulative points earned across all steps

**Notes:**
- For MVP, only tracks total points
- Designed to be easily extensible with additional metrics
- Each increment contains a snapshot of the tracker state after that increment
- Tracker state is updated incrementally, not recalculated from scratch

---

### GameState

Internal state management for active games (used by the engine service).

```python
class GameState:
    game: Game
    increments: dict[int, Increment]  # Keyed by increment_number
    processing_lock: bool = False
    processing_request_id: str | None = None
```

**Fields:**
- `game`: The game configuration and metadata
- `increments`: Map of unacknowledged increments
- `processing_lock`: Whether the game is currently being processed
- `processing_request_id`: ID of the request currently processing (for deduplication)

**Purpose:**
- Maintains in-memory state for fast access
- Manages concurrent request handling
- Stores unacknowledged increments for recovery

---

## API Models

These are Pydantic models used for API request/response validation.

### Request Models

#### RegisterRequest
```python
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)
```

#### LoginRequest
```python
class LoginRequest(BaseModel):
    username: str
    password: str
```

#### CreateGameRequest
```python
class CreateGameRequest(BaseModel):
    game_name: str = Field(min_length=1, max_length=100)
    step_length: float = Field(gt=0, default=1.0)
    max_steps_per_request: int = Field(ge=1, le=1000, default=100)
```

#### AdvanceGameRequest
```python
class AdvanceGameRequest(BaseModel):
    steps: int = Field(ge=1)
    from_increment: int = Field(ge=0)
    
    # Optional: request ID for deduplication
    request_id: str | None = None
```

#### AcknowledgeRequest
```python
class AcknowledgeRequest(BaseModel):
    up_to_increment: int = Field(ge=0)
```

---

### Response Models

#### AuthResponse
```python
class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # Seconds
```

#### PlayerResponse
```python
class PlayerResponse(BaseModel):
    player_id: UUID
    username: str
    email: str
    created_at: datetime
    active_games: int = 0
```

#### GameResponse
```python
class GameResponse(BaseModel):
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
    current_tracker: TrackerResponse
```

#### TrackerResponse
```python
class TrackerResponse(BaseModel):
    total_points: int
```

#### EventResponse
```python
class EventResponse(BaseModel):
    event_type: str
    step_number: int
    data: dict[str, Any]
    timestamp: datetime
```

#### IncrementResponse
```python
class IncrementResponse(BaseModel):
    increment_number: int
    steps_executed: int
    events: list[EventResponse]
    tracker: TrackerResponse
    timestamp: datetime
```

#### AdvanceGameResponse
```python
class AdvanceGameResponse(BaseModel):
    game_id: UUID
    increment_number: int
    steps_executed: int
    step_length: float
    events: list[EventResponse]
    tracker: TrackerResponse
    total_steps_executed: int
    timestamp: datetime
```

#### GameListResponse
```python
class GameSummary(BaseModel):
    game_id: UUID
    game_name: str
    current_increment: int
    status: GameStatus
    created_at: datetime
    last_played_at: datetime | None

class GameListResponse(BaseModel):
    total: int
    games: list[GameSummary]
```

---

## Data Relationships

```
Player (1) ──────── (N) Game
                      │
                      │
                      ├── (1) Tracker (current state)
                      │
                      └── (N) Increment
                            │
                            ├── (1) Tracker (snapshot)
                            │
                            └── (N) Event
```

**Key Points:**
- A Player can have multiple Games
- Each Game has one current Tracker state
- Each Game has multiple Increments (unacknowledged history)
- Each Increment has a Tracker snapshot and multiple Events
- Events are tied to specific increments

---

## Memory Management Strategy

### Increment Cleanup

Increments are cleaned up based on client acknowledgment:

1. Client sends `from_increment: N` in advance request
2. Server validates that `N == current_increment`
3. Server processes new increment `N+1`
4. Server deletes increments `0` through `N-1` (keeping only `N` and `N+1`)
5. Client receives increment `N+1`
6. Next request will use `from_increment: N+1`

**Result:** Server typically stores only 1-2 increments per active game.

### Maximum Retention

Optional safety mechanism:
- Keep last `MAX_INCREMENTS_TO_RETAIN` increments (e.g., 10)
- Allow clients to recover from multiple failed requests
- Prevent unbounded memory growth if client never acknowledges

**Configuration:**
```python
# In config.py
MAX_INCREMENTS_TO_RETAIN = 10  # Keep at most 10 unacknowledged increments
```
