"""
Custom exceptions and global exception handlers.
Provides consistent error responses across the API.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging

logger = logging.getLogger(__name__)


# Custom Exceptions
class RepositoryNotFoundError(Exception):
    """Raised when repository is not found in database."""
    def __init__(self, message: str = "Repository not found"):
        self.message = message
        super().__init__(self.message)


class GitHubAPIError(Exception):
    """Raised when GitHub API request fails."""
    def __init__(self, message: str = "GitHub API error"):
        self.message = message
        super().__init__(self.message)


class InvalidRepositoryURLError(Exception):
    """Raised when repository URL is invalid or not found on GitHub."""
    def __init__(self, message: str = "Invalid repository URL"):
        self.message = message
        super().__init__(self.message)


# Exception Handlers
async def repository_not_found_handler(request: Request, exc: RepositoryNotFoundError) -> JSONResponse:
    """Handle repository not found errors."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "Not Found",
            "detail": str(exc.message)
        }
    )


async def github_api_error_handler(request: Request, exc: GitHubAPIError) -> JSONResponse:
    """Handle GitHub API errors."""
    logger.error(f"GitHub API error: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "error": "Service Unavailable",
            "detail": "GitHub API is currently unavailable. Please try again later."
        }
    )


async def invalid_repository_url_handler(request: Request, exc: InvalidRepositoryURLError) -> JSONResponse:
    """Handle invalid repository URL errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Unprocessable Entity",
            "detail": str(exc.message)
        }
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle Pydantic validation errors with detailed messages."""
    errors = []
    for error in exc.errors():
        field_path = ".".join(str(x) for x in error["loc"])
        errors.append({
            "field": field_path,
            "message": error["msg"],
            "type": error["type"]
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "detail": "Request validation failed",
            "errors": errors
        }
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected errors."""
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred. Please try again later."
        }
    )
