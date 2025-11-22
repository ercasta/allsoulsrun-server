# API Architecture

## Overview

The All Souls Run server is built using FastAPI, providing a RESTful API for game clients to interact with the game engine. The architecture follows a clean separation of concerns with distinct layers for API handling, business logic, and data management.

## Architecture Layers

### 1. API Layer (`/api`)
- **Routes/Endpoints**: Handle HTTP requests and responses
- **Request/Response Models**: Pydantic models for validation
- **Authentication**: JWT-based authentication middleware
- **Error Handling**: Standardized error responses

### 2. Service Layer (`/services`)
- **Game Service**: Manages game lifecycle and state
- **Player Service**: Handles player management
- **Engine Service**: Coordinates game engine operations
- **Tracker Service**: Manages event tracking and cumulative totals

### 3. Data Layer (`/data`)
- **Repository Pattern**: Abstract data access
- **In-Memory Storage**: Fast access for active games (with persistence options)
- **Models**: Core domain models (Game, Player, Increment, etc.)

### 4. Core Layer (`/core`)
- **Game Engine**: Step execution and event generation (placeholder for now)
- **Event System**: Event types and handling
- **Configuration**: Application settings

## Key Design Principles

### Stateful Session Management
Each game maintains state across multiple HTTP requests using increment-based tracking:
- Each "go on" request creates a new increment
- Client acknowledges received increments by providing the last increment number
- Server safely deletes acknowledged increments to manage memory

### Concurrency Handling
- Request deduplication based on increment numbers
- Optimistic locking to prevent race conditions
- Idempotent operations where possible

### Isolation
- Each player's games are completely isolated
- No cross-game data access
- Player can have multiple active games simultaneously

### Security
- JWT-based authentication for all endpoints
- Player-scoped access control
- Game ownership validation

## Technology Stack

- **FastAPI**: Modern, fast web framework
- **Pydantic**: Data validation and settings management
- **Python 3.11+**: Latest Python features
- **uvicorn**: ASGI server for production
- **python-jose**: JWT token handling
- **passlib**: Password hashing (if needed for user management)

## Project Structure

```
allsoulsrun-server/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py         # Authentication endpoints
│   │   │   ├── games.py        # Game management endpoints
│   │   │   └── players.py      # Player management endpoints
│   │   ├── dependencies.py     # Dependency injection
│   │   └── middleware.py       # Custom middleware
│   ├── models/
│   │   ├── __init__.py
│   │   ├── domain.py           # Core domain models
│   │   └── api.py              # API request/response models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── game_service.py
│   │   ├── player_service.py
│   │   ├── engine_service.py
│   │   └── tracker_service.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py           # Configuration
│   │   ├── security.py         # Auth utilities
│   │   └── exceptions.py       # Custom exceptions
│   └── data/
│       ├── __init__.py
│       ├── repositories.py     # Data access layer
│       └── storage.py          # In-memory storage
├── tests/
│   ├── __init__.py
│   ├── test_api/
│   ├── test_services/
│   └── test_core/
├── requirements.txt
└── README.md
```

## Data Flow

### Typical Request Flow

1. **Client Request** → API Endpoint
2. **Authentication** → Validate JWT token
3. **Request Validation** → Pydantic model validation
4. **Service Layer** → Business logic execution
5. **Engine/Tracker** → Game state updates
6. **Repository** → Data persistence
7. **Response** → Formatted JSON response

### "Go On" Request Flow

```
Client: POST /games/{game_id}/advance
  {
    "steps": 10,
    "from_increment": 5
  }

↓

1. Authenticate player
2. Validate game ownership
3. Check increment continuity (from_increment == current_increment)
4. Check for concurrent requests (deduplication)
5. Execute game steps via engine
6. Generate events
7. Create new increment with tracker totals
8. Acknowledge and delete old increments
9. Return new increment data

↓

Client receives:
  {
    "increment_number": 6,
    "steps_executed": 10,
    "events": [...],
    "tracker": {
      "total_points": 1523
    }
  }
```

## Scalability Considerations

### Current Implementation (MVP)
- In-memory storage for fast access
- Single-instance deployment
- Simple file-based persistence for recovery

### Future Enhancements
- Redis for distributed state management
- Database for long-term game history
- Horizontal scaling with shared state
- WebSocket support for real-time updates
- Event streaming for analytics
