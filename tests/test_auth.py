"""Basic tests for authentication endpoints."""


def test_health_check(client):
    """Test the health check endpoint."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


def test_register_player(client):
    """Test player registration."""
    response = client.post("/api/v1/auth/register", json={
        "username": "newplayer",
        "email": "newplayer@example.com",
        "password": "password123"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "newplayer"
    assert "player_id" in data


def test_login_success(client, test_player_credentials):
    """Test successful login."""
    # First register
    client.post("/api/v1/auth/register", json=test_player_credentials)
    
    # Then login
    response = client.post("/api/v1/auth/login", json={
        "username": test_player_credentials["username"],
        "password": test_player_credentials["password"]
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_failure(client):
    """Test login with invalid credentials."""
    response = client.post("/api/v1/auth/login", json={
        "username": "nonexistent",
        "password": "wrongpassword"
    })
    assert response.status_code == 401


def test_get_current_player(authenticated_client, test_player_credentials):
    """Test getting current player info."""
    response = authenticated_client.get("/api/v1/players/me")
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == test_player_credentials["username"]
