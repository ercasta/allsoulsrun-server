"""API dependencies for authentication and authorization."""
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError

from app.core.security import decode_access_token
from app.data.storage import storage
from app.models.domain import Player

# Define the security scheme (expects "Authorization: Bearer <token>")
security = HTTPBearer()


async def get_current_player(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Player:
    """
    Dependency to extract and validate the current authenticated player.
    
    This function:
    1. Extracts the JWT token from the Authorization header
    2. Decodes and verifies the token
    3. Extracts the player ID from the token claims
    4. Retrieves the player from storage
    5. Returns the player object for use in endpoint handlers
    
    Args:
        credentials: Automatically injected by FastAPI from Authorization header
        
    Returns:
        Player object for the authenticated user
        
    Raises:
        HTTPException 401: If token is invalid, expired, or player not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Step 1: Extract the token from credentials
        token = credentials.credentials
        
        # Step 2: Decode and verify the token
        payload = decode_access_token(token)
        
        # Step 3: Extract player_id from the 'sub' (subject) claim
        player_id_str: Optional[str] = payload.get("sub")
        if player_id_str is None:
            raise credentials_exception
        
        # Step 4: Convert to UUID
        try:
            player_id = UUID(player_id_str)
        except ValueError:
            raise credentials_exception
        
        # Step 5: Retrieve player from storage
        player = storage.get_player_by_id(player_id)
        if player is None:
            # Player doesn't exist (may have been deleted)
            raise credentials_exception
        
        # Step 6: Check if player account is active
        if not player.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive"
            )
        
        return player
        
    except JWTError:
        # Token is invalid, expired, or tampered with
        raise credentials_exception
        
    except Exception:
        # Catch any other unexpected errors
        raise credentials_exception


async def get_optional_player(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    )
) -> Optional[Player]:
    """
    Optional authentication dependency.
    
    Returns the authenticated player if a valid token is provided,
    otherwise returns None. Useful for endpoints that support
    both authenticated and anonymous access.
    
    Args:
        credentials: Optional credentials from Authorization header
        
    Returns:
        Player object if authenticated, None otherwise
    """
    if credentials is None:
        return None
    
    try:
        # Reuse the main authentication logic
        return await get_current_player(credentials)
    except HTTPException:
        # Authentication failed, return None instead of raising
        return None
