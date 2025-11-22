"""
All Souls Run Server - Main FastAPI Application

This is the entry point for the FastAPI server.
Run with: uvicorn app.main:app --reload
"""
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, players, games, health
from app.core.config import get_settings
from app.core.exceptions import (
    GameNotFoundException,
    PlayerNotFoundException,
    IncrementMismatchException,
    GameLockedException,
    UnauthorizedException,
    InvalidCredentialsException,
    DuplicateUsernameException,
    DuplicateEmailException,
    InvalidStepCountException
)

settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    All Souls Run Server - A FastAPI-based game server featuring:
    
    * **Step-based game progression** - Players advance games in configurable increments
    * **Event generation** - Game engine generates events during step execution
    * **Cumulative tracking** - Tracker maintains aggregate statistics
    * **Watermark-based memory management** - Efficient cleanup of acknowledged data
    * **Concurrency protection** - Safe handling of duplicate and concurrent requests
    * **Multi-game support** - Players can manage multiple isolated game instances
    
    ## Authentication
    
    Most endpoints require JWT bearer token authentication. Obtain a token via `/auth/login`.
    
    ## Key Concepts
    
    - **Increment**: Each "advance game" operation creates an increment with events and tracker data
    - **Watermark**: Client acknowledges increments via `from_increment` parameter
    - **Concurrency**: Server uses locks and increment checks to prevent race conditions
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Exception Handlers
# ============================================================================

# The custom exceptions already raise HTTPException, but we can add
# global handlers for consistent error responses if needed

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled exceptions.
    
    In production, you might want to log these to a monitoring service.
    """
    if settings.debug:
        # In debug mode, re-raise to see full traceback
        raise exc
    
    # In production, return generic error
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error_code": "INTERNAL_ERROR",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


# ============================================================================
# Include Routers
# ============================================================================

# API v1 routes
app.include_router(auth.router, prefix="/api/v1")
app.include_router(players.router, prefix="/api/v1")
app.include_router(games.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint - provides basic API information.
    """
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/api/v1/health"
    }


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """
    Run on application startup.
    
    This is where you might:
    - Initialize database connections
    - Load configuration
    - Start background tasks
    - Verify dependencies
    """
    print(f"🚀 {settings.app_name} v{settings.app_version} starting up...")
    print(f"📝 Documentation available at: /docs")
    print(f"🔧 Debug mode: {settings.debug}")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Run on application shutdown.
    
    This is where you might:
    - Close database connections
    - Save state to disk
    - Clean up resources
    """
    print(f"👋 {settings.app_name} shutting down...")


# ============================================================================
# Development Helper
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
