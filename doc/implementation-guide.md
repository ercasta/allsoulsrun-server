# Implementation Guide

## Overview

This guide provides step-by-step instructions for implementing the FastAPI server. Follow these phases to build a working MVP incrementally.

---

## Phase 1: Project Setup

### 1.1 Create Project Structure

```bash
mkdir allsoulsrun-server
cd allsoulsrun-server

# Create directory structure
mkdir -p app/api/routes
mkdir -p app/models
mkdir -p app/services
mkdir -p app/core
mkdir -p app/data
mkdir -p tests
mkdir -p doc
```

### 1.2 Initialize Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Unix/Mac)
source venv/bin/activate
```

### 1.3 Create requirements.txt

```txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2
```

### 1.4 Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Phase 2: Core Infrastructure

### 2.1 Configuration (`app/core/config.py`)

```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Application
    app_name: str = "All Souls Run Server"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    
    # Game Configuration
    max_steps_per_request: int = 1000
    max_increments_to_retain: int = 10
    lock_timeout_seconds: int = 30
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

### 2.2 Security Utilities (`app/core/security.py`)

```python
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt

def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
```

### 2.3 Custom Exceptions (`app/core/exceptions.py`)

```python
from fastapi import HTTPException, status

class GameNotFoundException(HTTPException):
    def __init__(self, game_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game {game_id} not found"
        )

class PlayerNotFoundException(HTTPException):
    def __init__(self, player_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Player {player_id} not found"
        )

class IncrementMismatchException(HTTPException):
    def __init__(self, expected: int, received: int):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "Increment mismatch",
                "expected": expected,
                "received": received
            }
        )

class GameLockedException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_423_LOCKED,
            detail="Game is currently being processed. Please retry."
        )

class UnauthorizedException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resource"
        )
```

---

## Phase 3: Data Models

### 3.1 Domain Models (`app/models/domain.py`)

```python
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4
from typing import Any

class GameStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"

@dataclass
class Tracker:
    total_points: int = 0

@dataclass
class Event:
    event_id: UUID
    event_type: str
    step_number: int
    data: dict[str, Any]
    timestamp: datetime

@dataclass
class Increment:
    increment_number: int
    game_id: UUID
    steps_executed: int
    step_length: float
    events: list[Event]
    tracker_snapshot: Tracker
    total_steps_executed: int
    timestamp: datetime
    acknowledged: bool = False

@dataclass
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

@dataclass
class Player:
    player_id: UUID
    username: str
    email: str
    hashed_password: str
    created_at: datetime
    is_active: bool = True

@dataclass
class GameState:
    game: Game
    increments: dict[int, Increment] = field(default_factory=dict)
    processing_lock: bool = False
    processing_request_id: str | None = None
    processing_started_at: datetime | None = None
    recent_request_ids: set[str] = field(default_factory=set)
```

### 3.2 API Models (`app/models/api.py`)

```python
from pydantic import BaseModel, Field, EmailStr
from datetime import datetime
from uuid import UUID
from typing import Any

# Request Models
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)

class LoginRequest(BaseModel):
    username: str
    password: str

class CreateGameRequest(BaseModel):
    game_name: str = Field(min_length=1, max_length=100)
    step_length: float = Field(gt=0, default=1.0)
    max_steps_per_request: int = Field(ge=1, le=1000, default=100)

class AdvanceGameRequest(BaseModel):
    steps: int = Field(ge=1)
    from_increment: int = Field(ge=0)
    request_id: str | None = None

# Response Models
class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class TrackerResponse(BaseModel):
    total_points: int

class EventResponse(BaseModel):
    event_type: str
    step_number: int
    data: dict[str, Any]
    timestamp: datetime

class PlayerResponse(BaseModel):
    player_id: UUID
    username: str
    email: str
    created_at: datetime
    active_games: int = 0

class GameResponse(BaseModel):
    game_id: UUID
    player_id: UUID
    game_name: str
    step_length: float
    max_steps_per_request: int
    current_increment: int
    total_steps_executed: int
    status: str
    created_at: datetime
    last_played_at: datetime | None
    current_tracker: TrackerResponse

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

---

## Phase 4: Data Layer

### 4.1 In-Memory Storage (`app/data/storage.py`)

```python
from typing import Dict
from uuid import UUID
from app.models.domain import Player, GameState

class InMemoryStorage:
    def __init__(self):
        self.players: Dict[UUID, Player] = {}
        self.players_by_username: Dict[str, Player] = {}
        self.game_states: Dict[UUID, GameState] = {}
    
    # Player operations
    def save_player(self, player: Player) -> None:
        self.players[player.player_id] = player
        self.players_by_username[player.username] = player
    
    def get_player_by_id(self, player_id: UUID) -> Player | None:
        return self.players.get(player_id)
    
    def get_player_by_username(self, username: str) -> Player | None:
        return self.players_by_username.get(username)
    
    # Game operations
    def save_game_state(self, game_state: GameState) -> None:
        self.game_states[game_state.game.game_id] = game_state
    
    def get_game_state(self, game_id: UUID) -> GameState | None:
        return self.game_states.get(game_id)
    
    def get_player_games(self, player_id: UUID) -> list[GameState]:
        return [gs for gs in self.game_states.values() 
                if gs.game.player_id == player_id]

# Global storage instance
storage = InMemoryStorage()
```

---

## Phase 5: Services

### 5.1 Engine Service (`app/services/engine_service.py`)

```python
from datetime import datetime
from uuid import uuid4
from app.models.domain import Event, Game
import random

class EngineService:
    """Placeholder engine - generates random point events"""
    
    def execute_steps(self, game: Game, num_steps: int) -> list[Event]:
        events = []
        current_step = game.total_steps_executed + 1
        
        for i in range(num_steps):
            step_number = current_step + i
            
            # Simple logic: 30% chance of earning points each step
            if random.random() < 0.3:
                points = random.randint(1, 10)
                event = Event(
                    event_id=uuid4(),
                    event_type="points_earned",
                    step_number=step_number,
                    data={"points": points},
                    timestamp=datetime.utcnow()
                )
                events.append(event)
        
        return events

engine_service = EngineService()
```

### 5.2 Tracker Service (`app/services/tracker_service.py`)

```python
from app.models.domain import Tracker, Event

class TrackerService:
    def apply_events(self, tracker: Tracker, events: list[Event]) -> Tracker:
        new_tracker = Tracker(total_points=tracker.total_points)
        
        for event in events:
            if event.event_type == "points_earned":
                new_tracker.total_points += event.data.get("points", 0)
        
        return new_tracker

tracker_service = TrackerService()
```

### 5.3 Game Service (`app/services/game_service.py`)

Implementation in next phase...

---

## Phase 6: API Routes

### 6.1 Authentication Dependencies (`app/api/dependencies.py`)

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from uuid import UUID
from app.core.security import decode_access_token
from app.data.storage import storage
from app.models.domain import Player

security = HTTPBearer()

async def get_current_player(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Player:
    try:
        token = credentials.credentials
        payload = decode_access_token(token)
        player_id = UUID(payload.get("sub"))
        
        player = storage.get_player_by_id(player_id)
        if player is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
        
        return player
        
    except (JWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
```

---

## Next Steps

Continue with:
1. **Complete Game Service** - Full implementation of game management logic
2. **API Route Handlers** - Implement all endpoints
3. **Main Application** - FastAPI app setup with middleware
4. **Testing** - Unit and integration tests
5. **Deployment** - Docker, environment configuration

Refer to:
- `api-endpoints.md` for endpoint specifications
- `concurrency-handling.md` for request handling logic
- `data-models.md` for complete model definitions
