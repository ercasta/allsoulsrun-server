"""Tests for game operations."""


def test_create_game(authenticated_client):
    """Test creating a new game."""
    response = authenticated_client.post("/api/v1/games", json={
        "game_name": "Test Game",
        "step_length": 1.0,
        "max_steps_per_request": 100
    })
    assert response.status_code == 201
    data = response.json()
    assert data["game_name"] == "Test Game"
    assert data["current_increment"] == 0
    assert data["total_steps_executed"] == 0


def test_advance_game(authenticated_client):
    """Test advancing a game."""
    # Create game
    create_response = authenticated_client.post("/api/v1/games", json={
        "game_name": "Test Game",
        "step_length": 1.0,
        "max_steps_per_request": 100
    })
    game_id = create_response.json()["game_id"]
    
    # Advance game
    response = authenticated_client.post(f"/api/v1/games/{game_id}/advance", json={
        "steps": 10,
        "from_increment": 0
    })
    assert response.status_code == 200
    data = response.json()
    assert data["increment_number"] == 1
    assert data["steps_executed"] == 10
    assert data["total_steps_executed"] == 10
    assert isinstance(data["events"], list)


def test_advance_game_increment_mismatch(authenticated_client):
    """Test that stale requests are rejected."""
    # Create game
    create_response = authenticated_client.post("/api/v1/games", json={
        "game_name": "Test Game"
    })
    game_id = create_response.json()["game_id"]
    
    # Advance once
    authenticated_client.post(f"/api/v1/games/{game_id}/advance", json={
        "steps": 5,
        "from_increment": 0
    })
    
    # Try to advance with old increment (should fail)
    response = authenticated_client.post(f"/api/v1/games/{game_id}/advance", json={
        "steps": 5,
        "from_increment": 0  # Stale increment
    })
    assert response.status_code == 409  # Conflict


def test_list_games(authenticated_client):
    """Test listing games."""
    # Create a couple of games
    authenticated_client.post("/api/v1/games", json={"game_name": "Game 1"})
    authenticated_client.post("/api/v1/games", json={"game_name": "Game 2"})
    
    # List games
    response = authenticated_client.get("/api/v1/games")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    assert len(data["games"]) >= 2
