# Authentication & Security

## Overview

The All Souls Run server uses **JWT (JSON Web Token)** based authentication to secure API endpoints. This document explains how authentication works, how to obtain and manage tokens, and security best practices.

---

## Authentication Flow

### 1. Registration & Login

```
┌─────────┐                                    ┌─────────┐
│ Client  │                                    │ Server  │
└────┬────┘                                    └────┬────┘
     │                                              │
     │  POST /auth/register                         │
     │  {username, email, password}                 │
     ├─────────────────────────────────────────────>│
     │                                              │
     │  201 Created                                 │
     │  {player_id, username, email, ...}           │
     │<─────────────────────────────────────────────┤
     │                                              │
     │  POST /auth/login                            │
     │  {username, password}                        │
     ├─────────────────────────────────────────────>│
     │                                              │
     │  200 OK                                      │
     │  {access_token, token_type, expires_in}      │
     │<─────────────────────────────────────────────┤
     │                                              │
     │  Store token securely                        │
     │                                              │
```

### 2. Authenticated Requests

```
┌─────────┐                                    ┌─────────┐
│ Client  │                                    │ Server  │
└────┬────┘                                    └────┬────┘
     │                                              │
     │  GET /players/me                             │
     │  Authorization: Bearer <token>               │
     ├─────────────────────────────────────────────>│
     │                                              │
     │                   ┌──────────────────────┐   │
     │                   │ 1. Verify signature  │   │
     │                   │ 2. Check expiration  │   │
     │                   │ 3. Extract player_id │   │
     │                   └──────────────────────┘   │
     │                                              │
     │  200 OK                                      │
     │  {player data}                               │
     │<─────────────────────────────────────────────┤
     │                                              │
```

---

## JWT Token Structure

### Token Format

A JWT consists of three parts separated by dots:

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
│────────── Header ──────────│────────────── Payload ──────────────│──────────── Signature ────────────│
```

### Token Contents

**Header:**
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

**Payload (Claims):**
```json
{
  "sub": "123e4567-e89b-12d3-a456-426614174000",  // Player ID
  "exp": 1732280400,                               // Expiration timestamp
  "iat": 1732276800                                // Issued at timestamp
}
```

- `sub` (Subject): The player's unique ID
- `exp` (Expiration): Unix timestamp when token expires
- `iat` (Issued At): Unix timestamp when token was created

**Signature:**
- HMAC SHA-256 signature
- Prevents token tampering
- Verified using server's secret key

---

## API Usage

### Registration

**Endpoint:** `POST /api/v1/auth/register`

**Request:**
```json
{
  "username": "player1",
  "email": "player1@example.com",
  "password": "securepassword123"
}
```

**Response:** `201 Created`
```json
{
  "player_id": "123e4567-e89b-12d3-a456-426614174000",
  "username": "player1",
  "email": "player1@example.com",
  "created_at": "2025-11-22T10:30:00Z",
  "active_games": 0
}
```

**Requirements:**
- Username: 3-50 characters, must be unique
- Email: Valid email format, must be unique
- Password: Minimum 8 characters

**Password Storage:**
- Passwords are hashed using bcrypt with salt
- Plain passwords are never stored
- Hash strength: 12 rounds (default)

---

### Login

**Endpoint:** `POST /api/v1/auth/login`

**Request:**
```json
{
  "username": "player1",
  "password": "securepassword123"
}
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Response Fields:**
- `access_token`: The JWT token to use for authentication
- `token_type`: Always "bearer" (HTTP Bearer authentication)
- `expires_in`: Token lifetime in seconds (default: 3600 = 1 hour)

**Error Responses:**

`401 Unauthorized` - Invalid credentials
```json
{
  "detail": "Invalid username or password",
  "error_code": "INVALID_CREDENTIALS",
  "timestamp": "2025-11-22T10:30:00Z"
}
```

---

### Using the Token

Include the token in the `Authorization` header of all authenticated requests:

```http
GET /api/v1/players/me HTTP/1.1
Host: localhost:8000
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Header Format:**
```
Authorization: Bearer <access_token>
```

**Important:**
- The word "Bearer" must be included
- There's a space between "Bearer" and the token
- The header is case-sensitive

---

## Client Implementation Examples

### JavaScript/TypeScript (React/Node.js)

```typescript
// auth.service.ts
class AuthService {
  private readonly API_BASE = 'http://localhost:8000/api/v1';
  private readonly TOKEN_KEY = 'auth_token';
  private readonly TOKEN_EXPIRY_KEY = 'auth_token_expiry';

  async register(username: string, email: string, password: string) {
    const response = await fetch(`${this.API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, email, password })
    });

    if (!response.ok) {
      throw new Error('Registration failed');
    }

    return await response.json();
  }

  async login(username: string, password: string) {
    const response = await fetch(`${this.API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });

    if (!response.ok) {
      throw new Error('Login failed');
    }

    const data = await response.json();
    
    // Store token and calculate expiry time
    this.setToken(data.access_token, data.expires_in);
    
    return data;
  }

  setToken(token: string, expiresIn: number) {
    const expiryTime = Date.now() + (expiresIn * 1000);
    localStorage.setItem(this.TOKEN_KEY, token);
    localStorage.setItem(this.TOKEN_EXPIRY_KEY, expiryTime.toString());
  }

  getToken(): string | null {
    const token = localStorage.getItem(this.TOKEN_KEY);
    const expiry = localStorage.getItem(this.TOKEN_EXPIRY_KEY);

    if (!token || !expiry) {
      return null;
    }

    // Check if token is expired
    if (Date.now() > parseInt(expiry)) {
      this.logout();
      return null;
    }

    return token;
  }

  logout() {
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.TOKEN_EXPIRY_KEY);
  }

  isAuthenticated(): boolean {
    return this.getToken() !== null;
  }

  // Add auth header to requests
  async authenticatedFetch(url: string, options: RequestInit = {}) {
    const token = this.getToken();
    
    if (!token) {
      throw new Error('Not authenticated');
    }

    const headers = {
      ...options.headers,
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    };

    const response = await fetch(url, { ...options, headers });

    // Handle 401 (token expired or invalid)
    if (response.status === 401) {
      this.logout();
      throw new Error('Authentication expired');
    }

    return response;
  }
}

export const authService = new AuthService();
```

**Usage Example:**
```typescript
// Login
try {
  await authService.login('player1', 'password123');
  console.log('Logged in successfully');
} catch (error) {
  console.error('Login failed:', error);
}

// Make authenticated request
try {
  const response = await authService.authenticatedFetch(
    'http://localhost:8000/api/v1/players/me'
  );
  const player = await response.json();
  console.log('Player:', player);
} catch (error) {
  console.error('Request failed:', error);
}
```

---

### Python Client

```python
# auth_client.py
import requests
from datetime import datetime, timedelta
from typing import Optional

class AuthClient:
    def __init__(self, base_url: str = "http://localhost:8000/api/v1"):
        self.base_url = base_url
        self.token: Optional[str] = None
        self.token_expiry: Optional[datetime] = None

    def register(self, username: str, email: str, password: str) -> dict:
        """Register a new player account."""
        response = requests.post(
            f"{self.base_url}/auth/register",
            json={
                "username": username,
                "email": email,
                "password": password
            }
        )
        response.raise_for_status()
        return response.json()

    def login(self, username: str, password: str) -> dict:
        """Login and store the authentication token."""
        response = requests.post(
            f"{self.base_url}/auth/login",
            json={
                "username": username,
                "password": password
            }
        )
        response.raise_for_status()
        
        data = response.json()
        self.token = data["access_token"]
        self.token_expiry = datetime.utcnow() + timedelta(seconds=data["expires_in"])
        
        return data

    def logout(self):
        """Clear the stored token."""
        self.token = None
        self.token_expiry = None

    def is_authenticated(self) -> bool:
        """Check if there's a valid token."""
        if not self.token or not self.token_expiry:
            return False
        
        # Check if token is expired
        if datetime.utcnow() > self.token_expiry:
            self.logout()
            return False
        
        return True

    def get_auth_headers(self) -> dict:
        """Get headers with authorization token."""
        if not self.is_authenticated():
            raise Exception("Not authenticated")
        
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def get(self, endpoint: str) -> dict:
        """Make authenticated GET request."""
        response = requests.get(
            f"{self.base_url}{endpoint}",
            headers=self.get_auth_headers()
        )
        response.raise_for_status()
        return response.json()

    def post(self, endpoint: str, data: dict) -> dict:
        """Make authenticated POST request."""
        response = requests.post(
            f"{self.base_url}{endpoint}",
            json=data,
            headers=self.get_auth_headers()
        )
        response.raise_for_status()
        return response.json()

# Usage
client = AuthClient()

# Register
client.register("player1", "player1@example.com", "password123")

# Login
client.login("player1", "password123")

# Make authenticated requests
player = client.get("/players/me")
print(f"Logged in as: {player['username']}")

games = client.get("/games")
print(f"Active games: {games['total']}")
```

---

### cURL Examples

**Register:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "player1",
    "email": "player1@example.com",
    "password": "securepassword123"
  }'
```

**Login:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "player1",
    "password": "securepassword123"
  }'
```

**Save token to variable:**
```bash
# Login and extract token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "player1", "password": "securepassword123"}' \
  | jq -r '.access_token')

# Use token in subsequent requests
curl -X GET http://localhost:8000/api/v1/players/me \
  -H "Authorization: Bearer $TOKEN"
```

---

## Token Management Best Practices

### Client-Side Storage

**Web Applications:**

✅ **Recommended:**
- Store in memory (JavaScript variable) for maximum security
- Use `sessionStorage` for session-only persistence
- Use `localStorage` with caution (vulnerable to XSS)

❌ **Avoid:**
- Storing in cookies without proper security flags
- Storing in URL parameters
- Storing in browser history

**Mobile Applications:**
- iOS: Use Keychain Services
- Android: Use KeyStore or EncryptedSharedPreferences

**Desktop Applications:**
- Use OS-specific secure storage (Keyring, Credential Manager)

---

### Token Refresh Strategy

Since tokens expire after 1 hour (default), implement a refresh strategy:

**Option 1: Proactive Refresh**
```typescript
class TokenManager {
  private refreshThreshold = 5 * 60 * 1000; // 5 minutes before expiry

  async ensureValidToken() {
    const expiry = this.getTokenExpiry();
    const timeUntilExpiry = expiry - Date.now();

    if (timeUntilExpiry < this.refreshThreshold) {
      // Token expires soon, re-login
      await this.reLogin();
    }
  }

  private async reLogin() {
    // Store credentials securely and re-login
    // Or implement a refresh token endpoint
    const credentials = this.getStoredCredentials();
    await authService.login(credentials.username, credentials.password);
  }
}
```

**Option 2: Reactive Refresh**
```typescript
async function handleApiError(error: Response) {
  if (error.status === 401) {
    // Token expired, try to re-login
    try {
      await reLogin();
      // Retry the original request
      return retryOriginalRequest();
    } catch (loginError) {
      // Re-login failed, redirect to login page
      redirectToLogin();
    }
  }
}
```

**Option 3: Remember Me (Future Enhancement)**
- Implement refresh tokens with longer expiry
- Refresh tokens can obtain new access tokens
- Requires additional server-side implementation

---

### Security Considerations

**Token Transmission:**
- ✅ Always use HTTPS in production
- ✅ Never log tokens in client-side console
- ✅ Never include tokens in URLs
- ❌ Don't send tokens over HTTP (unencrypted)

**Token Storage:**
- ✅ Clear tokens on logout
- ✅ Validate token expiry before use
- ✅ Handle token expiration gracefully
- ❌ Don't store tokens in plain text files

**Password Security:**
- ✅ Use strong passwords (min 8 characters)
- ✅ Never store plain passwords client-side
- ✅ Clear password fields after login
- ❌ Don't auto-fill passwords without user consent

---

## Server-Side Configuration

### Environment Variables

Create a `.env` file:

```env
# Security Settings
SECRET_KEY=your-super-secret-key-min-32-characters-long-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# For production, use a cryptographically secure key:
# python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Important:**
- Use a strong, random secret key
- Never commit the secret key to version control
- Rotate the secret key periodically
- Use different keys for dev/staging/production

### Password Hashing Configuration

**In `app/core/security.py`:**

```python
from passlib.context import CryptContext

# Configure password hashing
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Higher = more secure but slower
)

def hash_password(password: str) -> str:
    """Hash a password for storing."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)
```

**Bcrypt Rounds:**
- Default: 12 rounds
- Each round doubles the computation time
- Recommended: 12-14 for good security/performance balance

---

## Server-Side JWT Verification

### How Token Verification Works

When a client sends a request with a JWT token, the server performs several validation steps:

```
┌────────────────────────────────────────────────────────────────┐
│ 1. Extract Token from Authorization Header                     │
│    - Parse "Bearer <token>" format                             │
│    - Validate header format                                    │
└────────────────┬───────────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────────────┐
│ 2. Decode and Verify Token Signature                           │
│    - Decode JWT using secret key                               │
│    - Verify HMAC-SHA256 signature                              │
│    - Ensure token hasn't been tampered with                    │
└────────────────┬───────────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────────────┐
│ 3. Validate Token Claims                                       │
│    - Check expiration time (exp claim)                         │
│    - Verify token hasn't expired                               │
│    - Extract subject (sub claim = player_id)                   │
└────────────────┬───────────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────────────┐
│ 4. Verify Player Exists                                        │
│    - Look up player by player_id from token                    │
│    - Ensure player account is still active                     │
│    - Handle case where player was deleted                      │
└────────────────┬───────────────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────────────┐
│ 5. Attach Player to Request                                    │
│    - Make player object available to endpoint handlers         │
│    - Continue processing the request                           │
└────────────────────────────────────────────────────────────────┘
```

### Implementation

#### Step 1: Security Utilities (`app/core/security.py`)

```python
from datetime import datetime, timedelta
from jose import JWTError, jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError
from passlib.context import CryptContext
from app.core.config import get_settings
from typing import Optional

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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
```

#### Step 2: Authentication Dependency (`app/api/dependencies.py`)

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from uuid import UUID
from typing import Optional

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
        
    except JWTError as e:
        # Token is invalid, expired, or tampered with
        raise credentials_exception
        
    except Exception as e:
        # Catch any other unexpected errors
        raise credentials_exception


async def get_optional_player(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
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
```

#### Step 3: Using Authentication in Endpoints

```python
from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import get_current_player
from app.models.domain import Player
from app.models.api import PlayerResponse

router = APIRouter()

@router.get("/players/me", response_model=PlayerResponse)
async def get_current_player_info(
    current_player: Player = Depends(get_current_player)
):
    """
    Get information about the currently authenticated player.
    
    The `current_player` parameter is automatically populated by
    the `get_current_player` dependency, which validates the JWT token.
    """
    return PlayerResponse(
        player_id=current_player.player_id,
        username=current_player.username,
        email=current_player.email,
        created_at=current_player.created_at,
        active_games=0  # Calculate from storage
    )


@router.post("/games/{game_id}/advance")
async def advance_game(
    game_id: UUID,
    request: AdvanceGameRequest,
    current_player: Player = Depends(get_current_player)
):
    """
    Advance a game by executing steps.
    
    The endpoint automatically ensures:
    - The request has a valid JWT token
    - The token hasn't expired
    - The player exists and is active
    """
    # Verify the player owns the game
    game_state = storage.get_game_state(game_id)
    if game_state.game.player_id != current_player.player_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this game"
        )
    
    # Continue with game logic...
```

### Verification Process Details

#### 1. Token Extraction

The `HTTPBearer` security scheme automatically:
- Looks for the `Authorization` header
- Validates it has the format `Bearer <token>`
- Extracts the token part
- Raises 401 if header is missing or malformed

#### 2. Signature Verification

When `jwt.decode()` is called, python-jose:
- Splits the token into header, payload, and signature
- Recreates the signature using the header, payload, and secret key
- Compares the recreated signature with the token's signature
- **Raises `JWTError` if signatures don't match** (token tampered with)

```python
# Pseudo-code of what happens inside jwt.decode()
header, payload, signature = token.split('.')

# Recreate the signature
expected_signature = hmac_sha256(
    secret_key,
    f"{header}.{payload}"
)

# Compare signatures (constant-time comparison to prevent timing attacks)
if not constant_time_compare(signature, expected_signature):
    raise JWTError("Invalid signature")
```

#### 3. Expiration Validation

The library automatically checks the `exp` claim:
- Compares `exp` timestamp with current time
- **Raises `ExpiredSignatureError` if token has expired**
- Includes a small leeway (typically 0-60 seconds) for clock skew

```python
# Pseudo-code of expiration check
current_time = datetime.utcnow().timestamp()
expiration_time = payload['exp']

if current_time > expiration_time:
    raise ExpiredSignatureError("Token has expired")
```

#### 4. Player Verification

After token is validated, we verify:
- Player ID exists in the database/storage
- Player account is still active
- Player hasn't been deleted since token was issued

This is important because:
- Token might be valid but player was deleted
- Token might be valid but account was deactivated
- Prevents use of old tokens after account changes

### Security Considerations

#### What the Server Validates ✅

1. **Signature Integrity**
   - Token hasn't been modified
   - Token was created by this server
   - Secret key is correct

2. **Token Expiration**
   - Token hasn't expired
   - Current time < expiration time

3. **Token Structure**
   - Valid JWT format
   - Required claims present
   - Claims have correct types

4. **Player State**
   - Player exists in database
   - Player account is active
   - Player ID is valid UUID

#### What Could Go Wrong ❌

**1. Token Signature Invalid**
```
Cause: Token was modified or created with wrong secret key
Response: 401 Unauthorized
Client Action: Re-authenticate
```

**2. Token Expired**
```
Cause: Token age > ACCESS_TOKEN_EXPIRE_MINUTES
Response: 401 Unauthorized
Client Action: Re-login to get new token
```

**3. Player Not Found**
```
Cause: Player was deleted after token was issued
Response: 401 Unauthorized
Client Action: Re-register or contact support
```

**4. Malformed Token**
```
Cause: Token is not valid JWT format
Response: 401 Unauthorized
Client Action: Check token storage/transmission
```

**5. Missing Authorization Header**
```
Cause: Client didn't send Authorization header
Response: 403 Forbidden (by HTTPBearer)
Client Action: Include token in request
```

### Testing Token Verification

#### Unit Tests

```python
# tests/test_security.py
import pytest
from datetime import datetime, timedelta
from jose import jwt
from app.core.security import create_access_token, decode_access_token
from app.core.config import get_settings

settings = get_settings()

def test_create_and_decode_token():
    """Test token creation and decoding."""
    player_id = "123e4567-e89b-12d3-a456-426614174000"
    token = create_access_token(data={"sub": player_id})
    
    payload = decode_access_token(token)
    
    assert payload["sub"] == player_id
    assert "exp" in payload
    assert "iat" in payload


def test_expired_token_rejected():
    """Test that expired tokens are rejected."""
    player_id = "123e4567-e89b-12d3-a456-426614174000"
    
    # Create token that expired 1 hour ago
    past_time = datetime.utcnow() - timedelta(hours=1)
    token = jwt.encode(
        {"sub": player_id, "exp": past_time},
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    with pytest.raises(JWTError):
        decode_access_token(token)


def test_tampered_token_rejected():
    """Test that tampered tokens are rejected."""
    player_id = "123e4567-e89b-12d3-a456-426614174000"
    token = create_access_token(data={"sub": player_id})
    
    # Tamper with the token by changing a character
    tampered_token = token[:-1] + "X"
    
    with pytest.raises(JWTError):
        decode_access_token(tampered_token)


def test_wrong_secret_key_rejected():
    """Test that tokens signed with wrong key are rejected."""
    player_id = "123e4567-e89b-12d3-a456-426614174000"
    
    # Create token with wrong secret key
    wrong_token = jwt.encode(
        {"sub": player_id, "exp": datetime.utcnow() + timedelta(hours=1)},
        "wrong-secret-key",
        algorithm=settings.algorithm
    )
    
    with pytest.raises(JWTError):
        decode_access_token(wrong_token)
```

#### Integration Tests

```python
# tests/test_auth_endpoints.py
from fastapi.testclient import TestClient

def test_protected_endpoint_without_token(client: TestClient):
    """Protected endpoint should reject requests without token."""
    response = client.get("/api/v1/players/me")
    assert response.status_code == 403  # Forbidden (no token)


def test_protected_endpoint_with_invalid_token(client: TestClient):
    """Protected endpoint should reject invalid tokens."""
    response = client.get(
        "/api/v1/players/me",
        headers={"Authorization": "Bearer invalid_token_here"}
    )
    assert response.status_code == 401  # Unauthorized


def test_protected_endpoint_with_valid_token(client: TestClient):
    """Protected endpoint should accept valid tokens."""
    # Register and login
    client.post("/api/v1/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "password123"
    })
    
    login_response = client.post("/api/v1/auth/login", json={
        "username": "testuser",
        "password": "password123"
    })
    token = login_response.json()["access_token"]
    
    # Access protected endpoint
    response = client.get(
        "/api/v1/players/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"


def test_malformed_authorization_header(client: TestClient):
    """Test various malformed Authorization headers."""
    # Missing "Bearer" prefix
    response = client.get(
        "/api/v1/players/me",
        headers={"Authorization": "just-a-token"}
    )
    assert response.status_code == 403
    
    # Lowercase "bearer"
    response = client.get(
        "/api/v1/players/me",
        headers={"Authorization": "bearer token"}
    )
    assert response.status_code == 403
    
    # No space after Bearer
    response = client.get(
        "/api/v1/players/me",
        headers={"Authorization": "Bearertoken"}
    )
    assert response.status_code == 403
```

### Performance Considerations

#### Token Verification Cost

Each token verification involves:
1. **HMAC-SHA256 computation**: Very fast (~microseconds)
2. **Base64 decoding**: Very fast (~microseconds)
3. **JSON parsing**: Very fast (~microseconds)
4. **Database/storage lookup**: Depends on storage (memory: fast, DB: slower)

**Total time per request**: Typically **< 1ms** with in-memory storage

#### Optimization Tips

1. **Cache player lookups** (if using database):
```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_player_cached(player_id: UUID) -> Optional[Player]:
    return storage.get_player_by_id(player_id)
```

2. **Use connection pooling** for database access

3. **Consider storing minimal data in token** (only player_id, not full player object)

4. **Don't verify tokens multiple times** per request (FastAPI dependency injection handles this)

---

## Error Handling

### Common Authentication Errors

**401 Unauthorized - Invalid Credentials**
```json
{
  "detail": "Invalid username or password",
  "error_code": "INVALID_CREDENTIALS",
  "timestamp": "2025-11-22T10:30:00Z"
}
```

**401 Unauthorized - Token Expired**
```json
{
  "detail": "Token has expired",
  "error_code": "TOKEN_EXPIRED",
  "timestamp": "2025-11-22T10:30:00Z"
}
```

**401 Unauthorized - Invalid Token**
```json
{
  "detail": "Invalid authentication credentials",
  "error_code": "INVALID_TOKEN",
  "timestamp": "2025-11-22T10:30:00Z"
}
```

**409 Conflict - Duplicate Username/Email**
```json
{
  "detail": "Username already registered",
  "error_code": "DUPLICATE_USERNAME",
  "timestamp": "2025-11-22T10:30:00Z"
}
```

### Client Error Handling Pattern

```typescript
async function loginWithErrorHandling(username: string, password: string) {
  try {
    const response = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });

    if (!response.ok) {
      const error = await response.json();
      
      switch (response.status) {
        case 401:
          throw new Error('Invalid username or password');
        case 429:
          throw new Error('Too many login attempts. Please try again later.');
        default:
          throw new Error(`Login failed: ${error.detail}`);
      }
    }

    return await response.json();
  } catch (error) {
    console.error('Login error:', error);
    throw error;
  }
}
```

---

## Testing Authentication

### Manual Testing

**1. Register a user:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "email": "test@example.com", "password": "testpass123"}'
```

**2. Login:**
```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "testpass123"}' \
  | jq -r '.access_token')

echo "Token: $TOKEN"
```

**3. Test authenticated endpoint:**
```bash
curl -X GET http://localhost:8000/api/v1/players/me \
  -H "Authorization: Bearer $TOKEN"
```

**4. Test with invalid token:**
```bash
curl -X GET http://localhost:8000/api/v1/players/me \
  -H "Authorization: Bearer invalid_token_here"
# Should return 401 Unauthorized
```

### Automated Testing

```python
# tests/test_auth.py
import pytest
from fastapi.testclient import TestClient

def test_register_success(client: TestClient):
    response = client.post("/api/v1/auth/register", json={
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "password123"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "newuser"
    assert "player_id" in data

def test_login_success(client: TestClient):
    # First register
    client.post("/api/v1/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "password123"
    })
    
    # Then login
    response = client.post("/api/v1/auth/login", json={
        "username": "testuser",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_invalid_credentials(client: TestClient):
    response = client.post("/api/v1/auth/login", json={
        "username": "nonexistent",
        "password": "wrongpass"
    })
    assert response.status_code == 401

def test_authenticated_endpoint_without_token(client: TestClient):
    response = client.get("/api/v1/players/me")
    assert response.status_code == 401

def test_authenticated_endpoint_with_token(client: TestClient):
    # Register and login
    client.post("/api/v1/auth/register", json={
        "username": "authtest",
        "email": "auth@example.com",
        "password": "password123"
    })
    login_response = client.post("/api/v1/auth/login", json={
        "username": "authtest",
        "password": "password123"
    })
    token = login_response.json()["access_token"]
    
    # Use token
    response = client.get(
        "/api/v1/players/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
```

---

## Future Enhancements

### Potential Improvements

1. **Refresh Tokens**
   - Long-lived refresh tokens for obtaining new access tokens
   - Reduces need to re-enter credentials

2. **OAuth2 Integration**
   - Support for Google, GitHub, Discord authentication
   - Social login capabilities

3. **Multi-Factor Authentication (MFA)**
   - TOTP (Time-based One-Time Password)
   - SMS or email verification codes

4. **Rate Limiting**
   - Protect against brute force attacks
   - Limit login attempts per IP/user

5. **Session Management**
   - Track active sessions
   - Allow users to revoke tokens/sessions
   - Device management

6. **Password Reset**
   - Email-based password recovery
   - Secure reset tokens with expiration

---

## Summary

✅ **JWT-based authentication** provides stateless, scalable auth
✅ **Bcrypt password hashing** ensures secure credential storage  
✅ **Bearer token** format for API requests
✅ **1-hour token expiry** balances security and usability
✅ **Client libraries** available for easy integration

For implementation details, see:
- `app/core/security.py` - Security utilities
- `app/api/dependencies.py` - Auth middleware
- `app/api/routes/auth.py` - Auth endpoints
- OpenAPI specification for complete API reference
