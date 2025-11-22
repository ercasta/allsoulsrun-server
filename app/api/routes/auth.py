"""Authentication routes."""
from fastapi import APIRouter, status

from app.models.api import RegisterRequest, LoginRequest, AuthResponse, PlayerResponse
from app.services.player_service import player_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=PlayerResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest):
    """
    Register a new player account.
    
    - **username**: Unique username (3-50 characters)
    - **email**: Valid email address
    - **password**: Minimum 8 characters
    """
    player = player_service.register_player(
        username=request.username,
        email=request.email,
        password=request.password
    )
    
    return PlayerResponse(
        player_id=player.player_id,
        username=player.username,
        email=player.email,
        created_at=player.created_at,
        active_games=0
    )


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    """
    Login and receive JWT access token.
    
    - **username**: Your username
    - **password**: Your password
    
    Returns a JWT token to use in the Authorization header for subsequent requests.
    """
    return player_service.authenticate_player(
        username=request.username,
        password=request.password
    )
