"""Custom exception classes."""
from fastapi import HTTPException, status


class GameNotFoundException(HTTPException):
    """Exception raised when a game is not found."""
    
    def __init__(self, game_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game {game_id} not found"
        )


class PlayerNotFoundException(HTTPException):
    """Exception raised when a player is not found."""
    
    def __init__(self, player_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Player {player_id} not found"
        )


class IncrementMismatchException(HTTPException):
    """Exception raised when increment numbers don't match."""
    
    def __init__(self, expected: int, received: int, current: int):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": f"Increment mismatch. Expected from_increment={expected}, got {received}",
                "current_increment": current,
                "error_code": "INCREMENT_MISMATCH"
            }
        )


class GameLockedException(HTTPException):
    """Exception raised when a game is locked for processing."""
    
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_423_LOCKED,
            detail="Game is currently being processed by another request. Please retry.",
            headers={"Retry-After": "1"}
        )


class UnauthorizedException(HTTPException):
    """Exception raised when user is not authorized for a resource."""
    
    def __init__(self, detail: str = "Not authorized to access this resource"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


class InvalidCredentialsException(HTTPException):
    """Exception raised when login credentials are invalid."""
    
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )


class DuplicateUsernameException(HTTPException):
    """Exception raised when username already exists."""
    
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered"
        )


class DuplicateEmailException(HTTPException):
    """Exception raised when email already exists."""
    
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )


class InvalidStepCountException(HTTPException):
    """Exception raised when step count is invalid."""
    
    def __init__(self, min_steps: int, max_steps: int):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Steps must be between {min_steps} and {max_steps}"
        )
