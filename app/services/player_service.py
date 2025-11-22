"""Player service for managing player operations."""
from datetime import datetime
from uuid import uuid4

from app.core.exceptions import (
    DuplicateUsernameException,
    DuplicateEmailException,
    InvalidCredentialsException,
    PlayerNotFoundException
)
from app.core.security import hash_password, verify_password, create_access_token
from app.data.storage import storage
from app.models.domain import Player
from app.models.api import AuthResponse


class PlayerService:
    """Service for player-related operations."""
    
    def register_player(self, username: str, email: str, password: str) -> Player:
        """
        Register a new player.
        
        Args:
            username: Desired username
            email: Player's email address
            password: Plain text password
            
        Returns:
            Created Player object
            
        Raises:
            DuplicateUsernameException: If username already exists
            DuplicateEmailException: If email already exists
        """
        # Check for duplicates
        if storage.username_exists(username):
            raise DuplicateUsernameException()
        
        if storage.email_exists(email):
            raise DuplicateEmailException()
        
        # Create player
        player = Player(
            player_id=uuid4(),
            username=username,
            email=email,
            hashed_password=hash_password(password),
            created_at=datetime.utcnow(),
            is_active=True
        )
        
        # Save to storage
        storage.save_player(player)
        
        return player
    
    def authenticate_player(self, username: str, password: str) -> AuthResponse:
        """
        Authenticate a player and return JWT token.
        
        Args:
            username: Player's username
            password: Plain text password
            
        Returns:
            AuthResponse with JWT token
            
        Raises:
            InvalidCredentialsException: If credentials are invalid
        """
        # Get player by username
        player = storage.get_player_by_username(username)
        
        if not player:
            raise InvalidCredentialsException()
        
        # Verify password
        if not verify_password(password, player.hashed_password):
            raise InvalidCredentialsException()
        
        # Check if account is active
        if not player.is_active:
            raise InvalidCredentialsException()
        
        # Create JWT token
        access_token = create_access_token(
            data={"sub": str(player.player_id)}
        )
        
        from app.core.config import get_settings
        settings = get_settings()
        
        return AuthResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60
        )
    
    def get_player_by_id(self, player_id) -> Player:
        """
        Get a player by ID.
        
        Args:
            player_id: Player's unique identifier
            
        Returns:
            Player object
            
        Raises:
            PlayerNotFoundException: If player not found
        """
        player = storage.get_player_by_id(player_id)
        if not player:
            raise PlayerNotFoundException(str(player_id))
        return player
    
    def count_active_games(self, player_id) -> int:
        """
        Count number of active games for a player.
        
        Args:
            player_id: Player's unique identifier
            
        Returns:
            Number of active games
        """
        from app.models.domain import GameStatus
        games = storage.get_player_games(player_id, status=GameStatus.ACTIVE)
        return len(games)


# Global service instance
player_service = PlayerService()
