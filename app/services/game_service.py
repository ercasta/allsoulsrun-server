"""Game service for managing game operations."""
from datetime import datetime
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.core.engine import engine
from app.core.exceptions import (
    GameNotFoundException,
    UnauthorizedException,
    IncrementMismatchException,
    GameLockedException,
    InvalidStepCountException
)
from app.data.storage import storage
from app.models.domain import (
    Game,
    GameState,
    GameStatus,
    Increment
)
from app.services.tracker_service import tracker_service

settings = get_settings()


class GameService:
    """Service for game-related operations."""
    
    def create_game(
        self,
        player_id: UUID,
        game_name: str,
        step_length: float,
        max_steps_per_request: int
    ) -> Game:
        """
        Create a new game for a player.
        
        Args:
            player_id: Player's unique identifier
            game_name: Name for the game
            step_length: Length of each game step
            max_steps_per_request: Maximum steps per advance request
            
        Returns:
            Created Game object
        """
        # Create game
        game = Game(
            game_id=uuid4(),
            player_id=player_id,
            game_name=game_name,
            step_length=step_length,
            max_steps_per_request=max_steps_per_request,
            current_increment=0,
            total_steps_executed=0,
            status=GameStatus.ACTIVE,
            created_at=datetime.utcnow(),
            last_played_at=None,
            current_tracker=tracker_service.create_initial_tracker()
        )
        
        # Create game state
        game_state = GameState(game=game)
        
        # Initialize game engine state
        engine.calculate_initial_state(game)
        
        # Save to storage
        storage.save_game_state(game_state)
        
        return game
    
    def get_game(self, game_id: UUID, player_id: UUID) -> Game:
        """
        Get a game by ID, verifying ownership.
        
        Args:
            game_id: Game's unique identifier
            player_id: Player's unique identifier (for ownership check)
            
        Returns:
            Game object
            
        Raises:
            GameNotFoundException: If game not found
            UnauthorizedException: If player doesn't own the game
        """
        game_state = storage.get_game_state(game_id)
        
        if not game_state:
            raise GameNotFoundException(str(game_id))
        
        if game_state.game.player_id != player_id:
            raise UnauthorizedException("Not authorized to access this game")
        
        return game_state.game
    
    def list_games(
        self,
        player_id: UUID,
        status: GameStatus | None = None,
        limit: int = 20,
        offset: int = 0
    ) -> tuple[list[Game], int]:
        """
        List all games for a player.
        
        Args:
            player_id: Player's unique identifier
            status: Optional status filter
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            Tuple of (list of games, total count)
        """
        game_states = storage.get_player_games(player_id, status=status)
        total = len(game_states)
        
        # Sort by last_played_at descending (most recent first)
        game_states.sort(
            key=lambda gs: gs.game.last_played_at or gs.game.created_at,
            reverse=True
        )
        
        # Apply pagination
        game_states = game_states[offset:offset + limit]
        
        games = [gs.game for gs in game_states]
        
        return games, total
    
    def delete_game(self, game_id: UUID, player_id: UUID) -> None:
        """
        Delete (archive) a game.
        
        Args:
            game_id: Game's unique identifier
            player_id: Player's unique identifier (for ownership check)
            
        Raises:
            GameNotFoundException: If game not found
            UnauthorizedException: If player doesn't own the game
        """
        game_state = storage.get_game_state(game_id)
        
        if not game_state:
            raise GameNotFoundException(str(game_id))
        
        if game_state.game.player_id != player_id:
            raise UnauthorizedException("Not authorized to delete this game")
        
        # Mark as archived instead of deleting
        game_state.game.status = GameStatus.ARCHIVED
        storage.save_game_state(game_state)
    
    def advance_game(
        self,
        game_id: UUID,
        player_id: UUID,
        steps: int,
        from_increment: int,
        request_id: str | None = None
    ) -> Increment:
        """
        Advance a game by executing steps.
        
        This is the main gameplay endpoint with full concurrency protection:
        1. Validates ownership
        2. Checks increment continuity
        3. Acquires processing lock
        4. Executes steps via engine
        5. Updates tracker
        6. Creates increment
        7. Cleans up old increments
        
        Args:
            game_id: Game's unique identifier
            player_id: Player's unique identifier
            steps: Number of steps to execute
            from_increment: Last increment acknowledged by client
            request_id: Optional request ID for deduplication
            
        Returns:
            New Increment object
            
        Raises:
            GameNotFoundException: If game not found
            UnauthorizedException: If player doesn't own game
            IncrementMismatchException: If increment numbers don't match
            GameLockedException: If game is locked by another request
            InvalidStepCountException: If step count is out of range
        """
        # 1. Get game state
        game_state = storage.get_game_state(game_id)
        
        if not game_state:
            raise GameNotFoundException(str(game_id))
        
        # 2. Validate ownership
        if game_state.game.player_id != player_id:
            raise UnauthorizedException("Not authorized to access this game")
        
        # 3. Check for duplicate request (optional deduplication)
        if request_id and request_id in game_state.recent_request_ids:
            # Return cached increment if available
            for increment in game_state.increments.values():
                if hasattr(increment, 'request_id') and increment.request_id == request_id:
                    return increment
        
        # 4. Check increment continuity
        if from_increment != game_state.game.current_increment:
            raise IncrementMismatchException(
                expected=game_state.game.current_increment,
                received=from_increment,
                current=game_state.game.current_increment
            )
        
        # 5. Validate step count
        if steps < 1 or steps > game_state.game.max_steps_per_request:
            raise InvalidStepCountException(1, game_state.game.max_steps_per_request)
        
        # 6. Try to acquire processing lock
        if game_state.processing_lock:
            # Check if lock is stale
            if self._is_lock_stale(game_state):
                self._release_lock(game_state)
            else:
                raise GameLockedException()
        
        # 7. Acquire lock
        self._acquire_lock(game_state, request_id or str(uuid4()))
        
        try:
            # 8. Execute game steps via engine
            events = engine.execute_steps(game_state.game, steps)
            
            # 9. Update tracker
            new_tracker = tracker_service.apply_events(
                game_state.game.current_tracker,
                events
            )
            
            # 10. Create new increment
            new_increment_number = game_state.game.current_increment + 1
            increment = Increment(
                increment_number=new_increment_number,
                game_id=game_id,
                steps_executed=steps,
                step_length=game_state.game.step_length,
                events=events,
                tracker_snapshot=new_tracker,
                total_steps_executed=game_state.game.total_steps_executed + steps,
                timestamp=datetime.utcnow(),
                acknowledged=False
            )
            
            # 11. Store increment
            game_state.increments[new_increment_number] = increment
            
            # 12. Update game state
            game_state.game.current_increment = new_increment_number
            game_state.game.total_steps_executed += steps
            game_state.game.current_tracker = new_tracker
            game_state.game.last_played_at = datetime.utcnow()
            
            # 13. Cleanup old increments (acknowledge from_increment)
            self._cleanup_acknowledged_increments(game_state, from_increment)
            
            # 14. Cache request ID
            if request_id:
                game_state.recent_request_ids.add(request_id)
                # Limit cache size
                if len(game_state.recent_request_ids) > 100:
                    game_state.recent_request_ids.pop()
            
            # 15. Save updated game state
            storage.save_game_state(game_state)
            
            return increment
            
        finally:
            # Always release lock
            self._release_lock(game_state)
    
    def get_increments(
        self,
        game_id: UUID,
        player_id: UUID,
        from_increment: int | None = None,
        limit: int = 10
    ) -> tuple[list[Increment], int]:
        """
        Get unacknowledged increments for a game.
        
        Args:
            game_id: Game's unique identifier
            player_id: Player's unique identifier
            from_increment: Optional starting increment number
            limit: Maximum number of increments to return
            
        Returns:
            Tuple of (list of increments, current increment number)
            
        Raises:
            GameNotFoundException: If game not found
            UnauthorizedException: If player doesn't own game
        """
        game_state = storage.get_game_state(game_id)
        
        if not game_state:
            raise GameNotFoundException(str(game_id))
        
        if game_state.game.player_id != player_id:
            raise UnauthorizedException("Not authorized to access this game")
        
        # Get increments
        increments = list(game_state.increments.values())
        
        # Filter by from_increment if specified
        if from_increment is not None:
            increments = [inc for inc in increments if inc.increment_number >= from_increment]
        
        # Sort by increment number
        increments.sort(key=lambda inc: inc.increment_number)
        
        # Apply limit
        increments = increments[:limit]
        
        return increments, game_state.game.current_increment
    
    def acknowledge_increments(
        self,
        game_id: UUID,
        player_id: UUID,
        up_to_increment: int
    ) -> int:
        """
        Acknowledge increments up to a certain number.
        
        Args:
            game_id: Game's unique identifier
            player_id: Player's unique identifier
            up_to_increment: Acknowledge all increments up to this number
            
        Returns:
            Number of increments deleted
            
        Raises:
            GameNotFoundException: If game not found
            UnauthorizedException: If player doesn't own game
        """
        game_state = storage.get_game_state(game_id)
        
        if not game_state:
            raise GameNotFoundException(str(game_id))
        
        if game_state.game.player_id != player_id:
            raise UnauthorizedException("Not authorized to access this game")
        
        # Delete increments up to and including up_to_increment
        deleted_count = 0
        increments_to_delete = [
            inc_num for inc_num in game_state.increments.keys()
            if inc_num <= up_to_increment
        ]
        
        for inc_num in increments_to_delete:
            del game_state.increments[inc_num]
            deleted_count += 1
        
        storage.save_game_state(game_state)
        
        return deleted_count
    
    # ========================================================================
    # Lock management helpers
    # ========================================================================
    
    def _acquire_lock(self, game_state: GameState, request_id: str) -> None:
        """Acquire processing lock for a game."""
        game_state.processing_lock = True
        game_state.processing_request_id = request_id
        game_state.processing_started_at = datetime.utcnow()
    
    def _release_lock(self, game_state: GameState) -> None:
        """Release processing lock for a game."""
        game_state.processing_lock = False
        game_state.processing_request_id = None
        game_state.processing_started_at = None
    
    def _is_lock_stale(self, game_state: GameState) -> bool:
        """Check if processing lock is stale (timed out)."""
        if not game_state.processing_started_at:
            return False
        
        elapsed = (datetime.utcnow() - game_state.processing_started_at).total_seconds()
        return elapsed > settings.lock_timeout_seconds
    
    def _cleanup_acknowledged_increments(self, game_state: GameState, acknowledged_increment: int) -> None:
        """
        Delete increments that have been acknowledged by the client.
        
        Args:
            game_state: Game state to clean up
            acknowledged_increment: Last increment acknowledged by client
        """
        # Delete all increments up to (but not including) acknowledged_increment
        # We keep the acknowledged increment itself for one more round
        increments_to_delete = [
            inc_num for inc_num in game_state.increments.keys()
            if inc_num < acknowledged_increment
        ]
        
        for inc_num in increments_to_delete:
            del game_state.increments[inc_num]
        
        # Also enforce max retention limit
        if len(game_state.increments) > settings.max_increments_to_retain:
            # Sort increment numbers
            inc_numbers = sorted(game_state.increments.keys())
            # Delete oldest ones
            to_delete = inc_numbers[:-settings.max_increments_to_retain]
            for inc_num in to_delete:
                del game_state.increments[inc_num]


# Global service instance
game_service = GameService()
