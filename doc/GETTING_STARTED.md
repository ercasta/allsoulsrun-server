# Getting Started with All Souls Run Server

## Quick Start Guide

### 1. Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- Virtual environment tool (venv)

### 2. Installation

```bash
# Navigate to the project directory
cd allsoulsrun-server

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On Unix/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

```bash
# Copy the example environment file
copy .env.example .env   # Windows
# cp .env.example .env   # Unix/Mac

# Edit .env and change the SECRET_KEY
# Generate a secure key with:
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Important**: Change the `SECRET_KEY` in `.env` before deploying to production!

### 4. Run the Server

```bash
# Development mode (with auto-reload)
uvicorn app.main:app --reload --port 8000

# Or using Python directly
python -m app.main
```

The server will start at `http://localhost:8000`

### 5. Access the API Documentation

Open your browser and navigate to:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### 6. Test the API

#### Using the Interactive Docs

1. Go to http://localhost:8000/docs
2. Click on `/auth/register` and try it out
3. Register a new player
4. Login via `/auth/login` to get a token
5. Click "Authorize" button at the top and paste your token
6. Try creating a game and advancing it!

#### Using cURL

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Register a player
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"player1\",\"email\":\"player1@example.com\",\"password\":\"password123\"}"

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"player1\",\"password\":\"password123\"}"

# Save the token from the response
set TOKEN=<your-token-here>

# Create a game
curl -X POST http://localhost:8000/api/v1/games \
  -H "Authorization: Bearer %TOKEN%" \
  -H "Content-Type: application/json" \
  -d "{\"game_name\":\"My Game\",\"step_length\":1.0,\"max_steps_per_request\":100}"

# Advance the game (save game_id from previous response)
curl -X POST http://localhost:8000/api/v1/games/<game_id>/advance \
  -H "Authorization: Bearer %TOKEN%" \
  -H "Content-Type: application/json" \
  -d "{\"steps\":10,\"from_increment\":0}"
```

### 7. Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_auth.py

# Run in verbose mode
pytest -v
```

## Project Structure

```
allsoulsrun-server/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── api/
│   │   ├── dependencies.py  # Auth dependencies
│   │   └── routes/          # API endpoints
│   │       ├── auth.py
│   │       ├── games.py
│   │       ├── players.py
│   │       └── health.py
│   ├── core/
│   │   ├── config.py        # Settings
│   │   ├── security.py      # JWT & passwords
│   │   ├── exceptions.py    # Custom exceptions
│   │   └── engine.py        # Game engine (PLACEHOLDER)
│   ├── models/
│   │   ├── domain.py        # Business models
│   │   └── api.py           # Request/response models
│   ├── services/
│   │   ├── game_service.py
│   │   ├── player_service.py
│   │   └── tracker_service.py
│   └── data/
│       └── storage.py       # In-memory storage
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   └── test_games.py
├── doc/                     # Comprehensive documentation
├── requirements.txt
├── .env.example
└── README.md
```

## Next Steps

### Implementing the Game Engine

The current implementation has a placeholder game engine in `app/core/engine.py` that generates random point events. To implement your actual game logic:

1. **Open** `app/core/engine.py`
2. **Review** the `GameEngine.execute_steps()` method
3. **Replace** the placeholder logic with your game mechanics
4. **Define** your event types and data structures
5. **Test** thoroughly with various step counts

### Adding More Tracker Metrics

Currently, the tracker only tracks `total_points`. To add more metrics:

1. **Update** `app/models/domain.py` - Add fields to `Tracker` class
2. **Update** `app/models/api.py` - Add fields to `TrackerResponse`
3. **Update** `app/services/tracker_service.py` - Handle new event types
4. **Update** `app/core/engine.py` - Generate events for new metrics

### Database Integration

The current implementation uses in-memory storage. To add database persistence:

1. **Choose** a database (PostgreSQL, MongoDB, etc.)
2. **Install** database driver (`psycopg2`, `motor`, etc.)
3. **Create** database models/schemas
4. **Replace** `app/data/storage.py` with database repository
5. **Add** migrations (Alembic for SQL databases)

## Common Issues

### Port Already in Use

```bash
# On Windows, find and kill the process
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Or use a different port
uvicorn app.main:app --port 8001
```

### Import Errors

Make sure you've activated the virtual environment and installed dependencies:
```bash
pip install -r requirements.txt
```

### Secret Key Warnings

Always change the `SECRET_KEY` in `.env` for production deployments!

## Development Tips

### Auto-reload on Changes

```bash
uvicorn app.main:app --reload
```

### Debug Mode

Set `DEBUG=true` in `.env` to enable debug mode

### Code Formatting

```bash
# Format code with black
black app/

# Lint with ruff
ruff check app/

# Type check with mypy
mypy app/
```

## Production Deployment

### Using Gunicorn

```bash
pip install gunicorn

gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

### Environment Variables

Make sure to set:
- `DEBUG=false`
- Strong `SECRET_KEY`
- Appropriate `CORS_ORIGINS`

### HTTPS

Always use HTTPS in production. Consider using:
- Nginx as reverse proxy
- Let's Encrypt for SSL certificates
- Cloud load balancers (AWS ALB, GCP Load Balancer, etc.)

## Getting Help

- Check the `/docs` endpoint for API documentation
- Review documentation in `doc/` folder
- See `doc/authentication.md` for auth details
- See `doc/concurrency-handling.md` for advanced topics
- Check the OpenAPI spec at `doc/openapi.yaml`

## Additional Resources

- FastAPI Documentation: https://fastapi.tiangolo.com/
- Pydantic Documentation: https://docs.pydantic.dev/
- JWT.io: https://jwt.io/
