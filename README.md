# All Souls Run Server

A FastAPI-based game server for the All Souls Run game engine, featuring step-based game progression, event tracking, and robust concurrency handling.

## Overview

The All Souls Run server provides a RESTful API for game clients to interact with a step-based game engine. The server handles:

- **Step-based progression**: Players advance the game in configurable step increments
- **Event generation**: Game engine generates events during step execution
- **Cumulative tracking**: Tracker maintains aggregate statistics (currently total points)
- **Watermark-based memory management**: Efficient cleanup of acknowledged game data
- **Concurrency protection**: Safe handling of duplicate and concurrent requests
- **Multi-game support**: Players can manage multiple isolated game instances

## Key Features

### Increment-Based Architecture
Each "advance game" operation creates an **increment** containing:
- Events generated during the steps
- Cumulative tracker snapshot
- Step execution metadata

Increments are retained until acknowledged by the client, preventing data loss on network failures.

### Robust Concurrency Handling
- **Increment continuity checks**: Prevents stale/duplicate requests
- **Processing locks**: Ensures single-threaded game state updates
- **Request deduplication**: Optional client-provided request IDs for exact duplicate detection

### Secure & Isolated
- JWT-based authentication for all game operations
- Player-scoped access control
- Complete game isolation between players

## Documentation

Comprehensive documentation is available in the `doc/` folder:

- **[notes.md](doc/notes.md)** - Original high-level design notes
- **[api-architecture.md](doc/api-architecture.md)** - System architecture and design principles
- **[openapi.yaml](doc/openapi.yaml)** - **OpenAPI 3.0 specification** (machine-readable API contract)
- **[api-endpoints.md](doc/api-endpoints.md)** - Complete API endpoint reference (human-readable)
- **[authentication.md](doc/authentication.md)** - JWT authentication, security, and client implementation
- **[data-models.md](doc/data-models.md)** - Domain and API model specifications
- **[concurrency-handling.md](doc/concurrency-handling.md)** - Detailed concurrency mechanisms
- **[implementation-guide.md](doc/implementation-guide.md)** - Step-by-step implementation guide

## Quick Start

### Prerequisites

- Python 3.11 or higher
- pip and venv

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd allsoulsrun-server

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Unix/Mac

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --port 8000

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

You can also use the OpenAPI specification file (`doc/openapi.yaml`) with:
- **Swagger Editor**: https://editor.swagger.io (paste the YAML content)
- **Postman**: Import the OpenAPI spec to auto-generate requests
- **Code Generators**: Use tools like `openapi-generator` to generate client SDKs

## API Usage Example

### 1. Register a Player

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "player1",
    "email": "player1@example.com",
    "password": "securepass123"
  }'
```

### 2. Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "player1",
    "password": "securepass123"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### 3. Create a Game

```bash
curl -X POST http://localhost:8000/api/v1/games \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "game_name": "My First Run",
    "step_length": 1.0,
    "max_steps_per_request": 100
  }'
```

### 4. Advance the Game

```bash
curl -X POST http://localhost:8000/api/v1/games/{game_id}/advance \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "steps": 10,
    "from_increment": 0
  }'
```

Response:
```json
{
  "game_id": "uuid-here",
  "increment_number": 1,
  "steps_executed": 10,
  "events": [
    {
      "event_type": "points_earned",
      "step_number": 3,
      "data": {"points": 5},
      "timestamp": "2025-11-22T10:30:00Z"
    }
  ],
  "tracker": {
    "total_points": 15
  },
  "total_steps_executed": 10,
  "timestamp": "2025-11-22T10:30:00Z"
}
```

## Project Structure

```
allsoulsrun-server/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── routes/             # API endpoint handlers
│   │   ├── dependencies.py     # Dependency injection (auth, etc.)
│   │   └── middleware.py       # Custom middleware
│   ├── models/
│   │   ├── domain.py           # Core business models
│   │   └── api.py              # Request/response schemas
│   ├── services/
│   │   ├── game_service.py     # Game management logic
│   │   ├── engine_service.py   # Game engine (placeholder)
│   │   └── tracker_service.py  # Event tracking and aggregation
│   ├── core/
│   │   ├── config.py           # Application configuration
│   │   ├── security.py         # JWT and password utilities
│   │   └── exceptions.py       # Custom exception classes
│   └── data/
│       ├── storage.py          # In-memory storage layer
│       └── repositories.py     # Data access patterns
├── doc/
│   └── *.md                    # Comprehensive documentation
├── tests/
│   └── ...                     # Unit and integration tests
├── requirements.txt
└── README.md
```

## Configuration

Create a `.env` file in the project root:

```env
# Application
APP_NAME=All Souls Run Server
APP_VERSION=1.0.0
DEBUG=false

# Security
SECRET_KEY=your-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Game Configuration
MAX_STEPS_PER_REQUEST=1000
MAX_INCREMENTS_TO_RETAIN=10
LOCK_TIMEOUT_SECONDS=30
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Quality

```bash
# Format code
black app/

# Type checking
mypy app/

# Linting
ruff check app/
```

## Technology Stack

- **FastAPI** - Modern, fast web framework for building APIs
- **Pydantic** - Data validation using Python type annotations
- **Python-JOSE** - JavaScript Object Signing and Encryption for JWT
- **Passlib** - Password hashing library
- **Uvicorn** - Lightning-fast ASGI server

## Current Limitations (MVP)

- **In-memory storage**: Data is not persisted across server restarts
- **Simple game engine**: Placeholder logic generates random point events
- **Single tracker metric**: Only tracks total points (easily extensible)
- **No database**: Future versions will add database persistence

## Roadmap

- [ ] Database integration (PostgreSQL/MongoDB)
- [ ] Redis for distributed state management
- [ ] Advanced game engine implementation
- [ ] WebSocket support for real-time updates
- [ ] Game replay/history features
- [ ] Admin API for game monitoring
- [ ] Horizontal scaling support
- [ ] Docker containerization

## Contributing

1. Read the documentation in `doc/`
2. Follow the implementation guide for architecture patterns
3. Write tests for new features
4. Ensure code passes linting and type checking

## License

See [LICENSE](LICENSE) file for details.

## Support

For questions or issues:
- Review the documentation in `doc/`
- Check API documentation at `/docs` endpoint
- Review concurrency handling guide for complex scenarios
