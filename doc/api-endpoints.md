# API Endpoints Specification

> **Note:** This document provides a human-readable overview of the API endpoints. For the complete, machine-readable specification, see [openapi.yaml](openapi.yaml) which follows the OpenAPI 3.0 standard and can be used with tools like Swagger Editor, Postman, or code generators.

## Authentication

All endpoints except `/auth/login` and `/auth/register` require a valid JWT token in the `Authorization` header:
```
Authorization: Bearer <token>
```

## Base URL
```
http://localhost:8000/api/v1
```

---

## Authentication Endpoints

### POST /auth/register
Register a new player account.

**Request:**
```json
{
  "username": "player1",
  "email": "player1@example.com",
  "password": "securepassword123"
}
```

**Response:** `201 Created`
```json
{
  "player_id": "uuid-here",
  "username": "player1",
  "email": "player1@example.com",
  "created_at": "2025-11-22T10:30:00Z"
}
```

### POST /auth/login
Login and receive JWT token.

**Request:**
```json
{
  "username": "player1",
  "password": "securepassword123"
}
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

---

## Player Endpoints

### GET /players/me
Get current authenticated player information.

**Response:** `200 OK`
```json
{
  "player_id": "uuid-here",
  "username": "player1",
  "email": "player1@example.com",
  "created_at": "2025-11-22T10:30:00Z",
  "active_games": 3
}
```

---

## Game Management Endpoints

### POST /games
Create a new game for the authenticated player.

**Request:**
```json
{
  "game_name": "My First Run",
  "step_length": 1.0,
  "max_steps_per_request": 100
}
```

**Response:** `201 Created`
```json
{
  "game_id": "game-uuid-here",
  "player_id": "player-uuid-here",
  "game_name": "My First Run",
  "step_length": 1.0,
  "max_steps_per_request": 100,
  "current_increment": 0,
  "created_at": "2025-11-22T10:35:00Z",
  "status": "active"
}
```

### GET /games
List all games for the authenticated player.

**Query Parameters:**
- `status` (optional): Filter by status (`active`, `paused`, `completed`)
- `limit` (optional): Number of results (default: 20)
- `offset` (optional): Pagination offset (default: 0)

**Response:** `200 OK`
```json
{
  "total": 3,
  "games": [
    {
      "game_id": "game-uuid-1",
      "game_name": "My First Run",
      "current_increment": 15,
      "status": "active",
      "created_at": "2025-11-22T10:35:00Z",
      "last_played_at": "2025-11-22T11:20:00Z"
    },
    {
      "game_id": "game-uuid-2",
      "game_name": "Speed Run",
      "current_increment": 42,
      "status": "active",
      "created_at": "2025-11-21T14:20:00Z",
      "last_played_at": "2025-11-22T09:15:00Z"
    }
  ]
}
```

### GET /games/{game_id}
Get detailed information about a specific game.

**Response:** `200 OK`
```json
{
  "game_id": "game-uuid-here",
  "player_id": "player-uuid-here",
  "game_name": "My First Run",
  "step_length": 1.0,
  "max_steps_per_request": 100,
  "current_increment": 15,
  "total_steps_executed": 523,
  "status": "active",
  "created_at": "2025-11-22T10:35:00Z",
  "last_played_at": "2025-11-22T11:20:00Z",
  "current_tracker": {
    "total_points": 1523
  }
}
```

### DELETE /games/{game_id}
Delete a game (marks as completed/archived).

**Response:** `204 No Content`

---

## Game Play Endpoints

### POST /games/{game_id}/advance
Advance the game by a number of steps (the main "go on" endpoint).

**Request:**
```json
{
  "steps": 10,
  "from_increment": 15
}
```

**Parameters:**
- `steps`: Number of steps to execute (1 to `max_steps_per_request`)
- `from_increment`: The last increment number the client has acknowledged

**Response:** `200 OK`
```json
{
  "game_id": "game-uuid-here",
  "increment_number": 16,
  "steps_executed": 10,
  "step_length": 1.0,
  "events": [
    {
      "event_type": "points_earned",
      "step_number": 524,
      "data": {
        "points": 5
      }
    },
    {
      "event_type": "points_earned",
      "step_number": 527,
      "data": {
        "points": 10
      }
    }
  ],
  "tracker": {
    "total_points": 1538
  },
  "total_steps_executed": 533,
  "timestamp": "2025-11-22T11:21:30Z"
}
```

**Error Responses:**

`409 Conflict` - Increment mismatch (stale request)
```json
{
  "detail": "Increment mismatch. Expected from_increment=16, got 15",
  "current_increment": 16
}
```

`400 Bad Request` - Invalid step count
```json
{
  "detail": "Steps must be between 1 and 100"
}
```

`423 Locked` - Concurrent request detected
```json
{
  "detail": "Game is currently being processed by another request. Please retry."
}
```

### GET /games/{game_id}/increments
Get historical increments (unacknowledged data).

**Query Parameters:**
- `from_increment` (optional): Start from this increment number
- `limit` (optional): Number of increments to return (default: 10)

**Response:** `200 OK`
```json
{
  "game_id": "game-uuid-here",
  "current_increment": 16,
  "increments": [
    {
      "increment_number": 14,
      "steps_executed": 5,
      "events": [...],
      "tracker": {
        "total_points": 1500
      },
      "timestamp": "2025-11-22T11:15:00Z"
    },
    {
      "increment_number": 15,
      "steps_executed": 10,
      "events": [...],
      "tracker": {
        "total_points": 1523
      },
      "timestamp": "2025-11-22T11:20:00Z"
    }
  ]
}
```

**Use Case:** Recovery endpoint if client loses data or needs to resync.

### POST /games/{game_id}/acknowledge
Explicitly acknowledge increments (alternative to using `from_increment` in advance).

**Request:**
```json
{
  "up_to_increment": 15
}
```

**Response:** `200 OK`
```json
{
  "acknowledged": 15,
  "increments_deleted": 15
}
```

---

## Health & Status Endpoints

### GET /health
Health check endpoint (no authentication required).

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2025-11-22T11:25:00Z"
}
```

### GET /status
Server status (requires authentication).

**Response:** `200 OK`
```json
{
  "active_games": 42,
  "total_players": 15,
  "server_uptime_seconds": 86400
}
```

---

## Error Response Format

All errors follow a consistent format:

```json
{
  "detail": "Human-readable error message",
  "error_code": "ERROR_CODE",
  "timestamp": "2025-11-22T11:25:00Z"
}
```

### Common HTTP Status Codes

- `200 OK`: Success
- `201 Created`: Resource created successfully
- `204 No Content`: Success with no response body
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Missing or invalid authentication
- `403 Forbidden`: Authenticated but not authorized
- `404 Not Found`: Resource not found
- `409 Conflict`: State conflict (e.g., increment mismatch)
- `423 Locked`: Resource temporarily locked (concurrent access)
- `500 Internal Server Error`: Server error
