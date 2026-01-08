"""
Repository API Endpoints.
Implements CRUD operations for GitHub repository analysis.
"""

from fastapi import APIRouter, Depends, status, Query
from typing import Optional
import math
from app.schemas.repository import (
    RepositoryCreate,
    RepositoryUpdate,
    RepositoryResponse,
    RepositoryListResponse
)
from app.services.repository_service import RepositoryService
from app.api.dependencies import get_repository_service

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post(
    "",
    response_model=RepositoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze a GitHub repository",
    description="Fetch repository data from GitHub API and store analysis in database",
    responses={
        201: {"description": "Repository analyzed successfully"},
        422: {"description": "Invalid GitHub URL or repository not found"},
        503: {"description": "GitHub API unavailable"}
    }
)
async def analyze_repository(
    repo_data: RepositoryCreate,
    service: RepositoryService = Depends(get_repository_service)
) -> RepositoryResponse:
    """
    Analyze a GitHub repository.
    
    This endpoint:
    1. Validates the GitHub URL format
    2. Fetches repository data from GitHub API (external integration)
    3. Stores the analysis in the database
    4. Returns the complete repository information
    
    **Note:** If the repository was already analyzed, returns the existing record.
    
    **Example Request:**
    ```json
    {
        "repo_url": "https://github.com/fastapi/fastapi"
    }
    ```
    """
    repository = await service.create_repository(repo_data)
    return repository


@router.get(
    "",
    response_model=RepositoryListResponse,
    summary="List analyzed repositories",
    description="Get paginated list of analyzed repositories with optional filters",
    responses={
        200: {"description": "List of repositories"}
    }
)
async def list_repositories(
    page: int = Query(1, ge=1, description="Page number (starts from 1)"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page (max 100)"),
    language: Optional[str] = Query(None, description="Filter by programming language", examples=["Python", "JavaScript"]),
    owner: Optional[str] = Query(None, description="Filter by repository owner", examples=["fastapi", "microsoft"]),
    service: RepositoryService = Depends(get_repository_service)
) -> RepositoryListResponse:
    """
    List all analyzed repositories with pagination and filtering.
    
    **Filters:**
    - `language`: Filter by primary programming language (case-sensitive)
    - `owner`: Filter by repository owner
    
    **Ordering:** Results are sorted by star count (descending)
    
    **Example:** `/api/v1/repositories?page=1&page_size=10&language=Python`
    """
    skip = (page - 1) * page_size
    repositories, total = await service.list_repositories(
        skip=skip,
        limit=page_size,
        language=language,
        owner=owner
    )
    
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    
    return RepositoryListResponse(
        repositories=repositories,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get(
    "/{repo_id}",
    response_model=RepositoryResponse,
    summary="Get repository by ID",
    description="Retrieve stored analysis for a specific repository",
    responses={
        200: {"description": "Repository found"},
        404: {"description": "Repository not found"}
    }
)
async def get_repository(
    repo_id: int,
    service: RepositoryService = Depends(get_repository_service)
) -> RepositoryResponse:
    """
    Get repository analysis by ID.
    
    Returns the stored repository data including:
    - Basic info (name, owner, description)
    - Statistics (stars, forks, watchers, open issues)
    - Metadata (language, timestamps, flags)
    """
    repository = await service.get_repository(repo_id)
    return repository


@router.put(
    "/{repo_id}",
    response_model=RepositoryResponse,
    summary="Update repository analysis",
    description="Refresh repository data from GitHub API",
    responses={
        200: {"description": "Repository updated successfully"},
        404: {"description": "Repository not found"},
        503: {"description": "GitHub API unavailable"}
    }
)
async def update_repository(
    repo_id: int,
    update_data: RepositoryUpdate,
    service: RepositoryService = Depends(get_repository_service)
) -> RepositoryResponse:
    """
    Update repository analysis.
    
    When `refresh=true` (default), fetches fresh data from GitHub API
    and updates all statistics (stars, forks, issues, etc.).
    
    **Example Request:**
    ```json
    {
        "refresh": true
    }
    ```
    """
    repository = await service.update_repository(repo_id, update_data)
    return repository


@router.delete(
    "/{repo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete repository analysis",
    description="Remove repository from the analysis database",
    responses={
        204: {"description": "Repository deleted successfully"},
        404: {"description": "Repository not found"}
    }
)
async def delete_repository(
    repo_id: int,
    service: RepositoryService = Depends(get_repository_service)
) -> None:
    """
    Delete repository analysis record.
    
    This permanently removes the repository from the database.
    The repository can be re-analyzed by calling POST with the same URL.
    """
    await service.delete_repository(repo_id)
