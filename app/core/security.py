"""Security utilities for authentication and password hashing."""
from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a password for storing.
    
    Args:
        password: Plain text password
        
    Returns:
        Bcrypt hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Stored hashed password
        
    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    
    Args:
        data: Dictionary containing claims to encode (e.g., {"sub": player_id})
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    # Add standard JWT claims
    to_encode.update({
        "exp": expire,  # Expiration time
        "iat": datetime.utcnow()  # Issued at time
    })
    
    # Encode the JWT
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """
    Decode and verify a JWT access token.
    
    This function performs several validations:
    1. Verifies the token signature using the secret key
    2. Checks that the token hasn't expired
    3. Validates the token structure
    
    Args:
        token: The JWT token string to decode
        
    Returns:
        Dictionary containing the token payload (claims)
        
    Raises:
        JWTError: If token is invalid, expired, or tampered with
        ExpiredSignatureError: If token has expired
        JWTClaimsError: If token claims are invalid
    """
    try:
        # Decode and verify the token
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        return payload
        
    except ExpiredSignatureError:
        # Token has expired
        raise JWTError("Token has expired")
        
    except JWTClaimsError:
        # Invalid token claims
        raise JWTError("Invalid token claims")
        
    except JWTError as e:
        # Other JWT errors (invalid signature, malformed token, etc.)
        raise JWTError(f"Invalid token: {str(e)}")
