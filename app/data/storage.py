"""In-memory storage for players and games."""
from typing import Optional
from uuid import UUID

from app.models.domain import Player, GameState, GameStatus


class InMemoryStorage:
    """
    In-memory storage for the MVP.
    
    Note: Data is lost on server restart. For production, replace with
    database persistence (PostgreSQL, MongoDB, etc.)
    """
    
    def __init__(self):
        """Initialize empty storage."""
        self.players: dict[UUID, Player] = {}
        self.players_by_username: dict[str, Player] = {}
        self.players_by_email: dict[str, Player] = {}
        self.game_states: dict[UUID, GameState] = {}
    
    # ========================================================================
    # Player operations
    # ========================================================================
    
    def save_player(self, player: Player) -> None:
        """
        Save a player to storage.
        
        Args:
            player: Player object to save
        """
        self.players[player.player_id] = player
        self.players_by_username[player.username] = player
        self.players_by_email[player.email] = player
    
    def get_player_by_id(self, player_id: UUID) -> Optional[Player]:
        """
        Get a player by ID.
        
        Args:
            player_id: Player's unique identifier
            
        Returns:
            Player object if found, None otherwise
        """
        return self.players.get(player_id)
    
    def get_player_by_username(self, username: str) -> Optional[Player]:
        """
        Get a player by username.
        
        Args:
            username: Player's username
            
        Returns:
            Player object if found, None otherwise
        """
        return self.players_by_username.get(username)
    
    def get_player_by_email(self, email: str) -> Optional[Player]:
        """
        Get a player by email.
        
        Args:
            email: Player's email address
            
        Returns:
            Player object if found, None otherwise
        """
        return self.players_by_email.get(email)
    
    def username_exists(self, username: str) -> bool:
        """Check if username already exists."""
        return username in self.players_by_username
    
    def email_exists(self, email: str) -> bool:
        """Check if email already exists."""
        return email in self.players_by_email
    
    # ========================================================================
    # Game operations
    # ========================================================================
    
    def save_game_state(self, game_state: GameState) -> None:
        """
        Save a game state to storage.
        
        Args:
            game_state: GameState object to save
        """
        self.game_states[game_state.game.game_id] = game_state
    
    def get_game_state(self, game_id: UUID) -> Optional[GameState]:
        """
        Get a game state by ID.
        
        Args:
            game_id: Game's unique identifier
            
        Returns:
            GameState object if found, None otherwise
        """
        return self.game_states.get(game_id)
    
    def get_player_games(self, player_id: UUID, status: Optional[GameStatus] = None) -> list[GameState]:
        """
        Get all games for a player.
        
        Args:
            player_id: Player's unique identifier
            status: Optional status filter
            
        Returns:
            List of GameState objects
        """
        games = [
            gs for gs in self.game_states.values()
            if gs.game.player_id == player_id
        ]
        
        if status:
            games = [gs for gs in games if gs.game.status == status]
        
        return games
    
    def delete_game(self, game_id: UUID) -> bool:
        """
        Delete a game from storage.
        
        Args:
            game_id: Game's unique identifier
            
        Returns:
            True if game was deleted, False if not found
        """
        if game_id in self.game_states:
            del self.game_states[game_id]
            return True
        return False
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    def count_active_games(self) -> int:
        """Count number of active games."""
        return sum(
            1 for gs in self.game_states.values()
            if gs.game.status == GameStatus.ACTIVE
        )
    
    def count_total_players(self) -> int:
        """Count total number of players."""
        return len(self.players)


# Global storage instance
storage = InMemoryStorage()
