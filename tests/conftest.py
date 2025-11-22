"""Configuration for pytest."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def test_player_credentials():
    """Return test player credentials."""
    return {
        "username": "testplayer",
        "email": "test@example.com",
        "password": "testpassword123"
    }


@pytest.fixture
def authenticated_client(client, test_player_credentials):
    """Create an authenticated test client."""
    # Register
    client.post("/api/v1/auth/register", json=test_player_credentials)
    
    # Login
    response = client.post("/api/v1/auth/login", json={
        "username": test_player_credentials["username"],
        "password": test_player_credentials["password"]
    })
    
    token = response.json()["access_token"]
    
    # Add auth header to client
    client.headers["Authorization"] = f"Bearer {token}"
    
    return client
