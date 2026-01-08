"""
Pydantic schemas for request/response validation.
Ensures strict data validation and consistent API contracts.
"""

from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional
import re


class RepositoryCreate(BaseModel):
    """
    Schema for creating a new repository analysis.
    Validates GitHub URL format.
    """
    repo_url: str = Field(
        ...,
        description="GitHub repository URL (e.g., https://github.com/owner/repo)",
        examples=["https://github.com/fastapi/fastapi", "https://github.com/tiangolo/sqlmodel"]
    )
    
    @field_validator('repo_url')
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        """Validate and normalize GitHub URL."""
        # Remove trailing slashes and whitespace
        v = v.strip().rstrip('/')
        
        # Match GitHub URL pattern
        pattern = r'^https?://(?:www\.)?github\.com/([a-zA-Z0-9_-]+)/([a-zA-Z0-9._-]+)/?$'
        match = re.match(pattern, v)
        
        if not match:
            raise ValueError(
                'Invalid GitHub repository URL. '
                'Expected format: https://github.com/owner/repo'
            )
        
        return v
    
    @property
    def owner_and_repo(self) -> tuple[str, str]:
        """Extract owner and repo name from URL."""
        pattern = r'github\.com/([^/]+)/([^/]+)'
        match = re.search(pattern, self.repo_url)
        if match:
            return match.group(1), match.group(2)
        raise ValueError("Invalid repository URL")


class RepositoryUpdate(BaseModel):
    """
    Schema for updating repository analysis.
    Currently only supports refreshing data from GitHub.
    """
    refresh: bool = Field(
        default=True,
        description="Whether to refresh data from GitHub API"
    )


class RepositoryResponse(BaseModel):
    """
    Schema for repository response.
    Returns all stored repository information.
    """
    id: int = Field(..., description="Internal repository ID")
    github_id: int = Field(..., description="GitHub's repository ID")
    owner: str = Field(..., description="Repository owner (user or organization)")
    name: str = Field(..., description="Repository name")
    full_name: str = Field(..., description="Full name (owner/repo)")
    description: Optional[str] = Field(None, description="Repository description")
    url: str = Field(..., description="GitHub repository URL")
    homepage: Optional[str] = Field(None, description="Project homepage URL")
    language: Optional[str] = Field(None, description="Primary programming language")
    stars: int = Field(..., description="Star count")
    forks: int = Field(..., description="Fork count")
    watchers: int = Field(..., description="Watcher count")
    open_issues: int = Field(..., description="Open issues count")
    size: int = Field(..., description="Repository size in KB")
    is_fork: bool = Field(..., description="Whether this repo is a fork")
    is_archived: bool = Field(..., description="Whether this repo is archived")
    is_private: bool = Field(..., description="Whether this repo is private")
    github_created_at: Optional[datetime] = Field(None, description="When repo was created on GitHub")
    github_updated_at: Optional[datetime] = Field(None, description="When repo was last updated on GitHub")
    github_pushed_at: Optional[datetime] = Field(None, description="When repo was last pushed to")
    created_at: datetime = Field(..., description="When analysis record was created")
    updated_at: Optional[datetime] = Field(None, description="When analysis record was last updated")
    
    class Config:
        from_attributes = True


class RepositoryListResponse(BaseModel):
    """
    Schema for paginated repository list response.
    Includes pagination metadata.
    """
    repositories: list[RepositoryResponse] = Field(..., description="List of repositories")
    total: int = Field(..., description="Total number of repositories")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    total_pages: int = Field(..., description="Total number of pages")


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str = Field(..., description="Overall health status")
    database: str = Field(..., description="Database connection status")
    github_api: str = Field(..., description="GitHub API status")
