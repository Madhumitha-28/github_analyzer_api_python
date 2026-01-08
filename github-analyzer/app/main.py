"""
GitHub Repository Analyzer API
Main FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import logging

from app.config import get_settings
from app.database import init_db
from app.api.v1.repositories import router as repositories_router
from app.services.github_service import GitHubService
from app.schemas.repository import HealthResponse
from app.exceptions import (
    RepositoryNotFoundError,
    GitHubAPIError,
    InvalidRepositoryURLError,
    repository_not_found_handler,
    github_api_error_handler,
    invalid_repository_url_handler,
    validation_exception_handler,
    general_exception_handler
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting GitHub Repository Analyzer API... - By Madhumitha Anandan")
    await init_db()
    logger.info("Database initialized successfully !!!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down GitHub Repository Analyzer API...")


# Create FastAPI application
app = FastAPI(
    title="GitHub Repository Analyzer",
    description="""
## Overview
A REST API service for analyzing GitHub repositories. 

This service fetches repository data from GitHub's API, stores it in a PostgreSQL database, 
and provides endpoints to manage and query the analyzed repositories.

## Features
- **Analyze** GitHub repositories by URL
- **Store** repository statistics (stars, forks, issues, etc.)
- **Query** repositories with pagination and filtering
- **Refresh** repository data from GitHub
- **Delete** repository records

## External Integration
- Integrates with **GitHub REST API** to fetch repository data
- Handles rate limiting and API errors gracefully
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Register exception handlers
app.add_exception_handler(RepositoryNotFoundError, repository_not_found_handler)
app.add_exception_handler(GitHubAPIError, github_api_error_handler)
app.add_exception_handler(InvalidRepositoryURLError, invalid_repository_url_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    repositories_router,
    prefix=settings.API_V1_PREFIX
)


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["health"],
    summary="Health Check",
    description="Check the health status of the API, database, and GitHub API"
)
async def health_check() -> HealthResponse:
    """
    Health check endpoint.
    
    Returns the status of:
    - API server
    - Database connection
    - GitHub API availability
    """
    github_service = GitHubService()
    github_healthy = await github_service.check_api_health()
    
    return HealthResponse(
        status="healthy",
        database="connected",
        github_api="available" if github_healthy else "unavailable"
    )


@app.get(
    "/",
    tags=["root"],
    summary="Root",
    description="API information and links"
)
async def root():
    """Root endpoint with API information."""
    return {
        "name": "GitHub Repository Analyzer API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG
    )
