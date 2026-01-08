"""
GitHub API Service.
Handles all interactions with GitHub's REST API.
"""

import httpx
from typing import Dict, Any
from datetime import datetime
from app.config import get_settings
from app.exceptions import GitHubAPIError, InvalidRepositoryURLError
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class GitHubService:
    """
    Service for interacting with GitHub REST API.
    
    Responsibilities:
    - Fetch repository data from GitHub
    - Transform GitHub API response to internal format
    - Handle API errors and rate limits
    - Check API health status
    """
    
    def __init__(self):
        self.base_url = settings.GITHUB_API_BASE_URL
        self.timeout = settings.GITHUB_API_TIMEOUT
        self.token = settings.GITHUB_API_TOKEN
    
    def _get_headers(self) -> Dict[str, str]:
        """Build headers for GitHub API requests."""
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-Repository-Analyzer/1.0"
        }
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers
    
    async def fetch_repository(self, owner: str, repo: str) -> Dict[str, Any]:
        """
        Fetch repository data from GitHub API.
        
        Args:
            owner: Repository owner (username or organization)
            repo: Repository name
        
        Returns:
            Transformed repository data dictionary
        
        Raises:
            InvalidRepositoryURLError: If repository not found (404)
            GitHubAPIError: If API request fails
        """
        url = f"{self.base_url}/repos/{owner}/{repo}"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url, headers=self._get_headers())
                
                # Handle specific HTTP errors
                if response.status_code == 404:
                    raise InvalidRepositoryURLError(
                        f"Repository '{owner}/{repo}' not found on GitHub. "
                        "Please verify the URL and ensure the repository is public."
                    )
                
                if response.status_code == 403:
                    # Check if rate limited
                    remaining = response.headers.get('X-RateLimit-Remaining', '0')
                    if remaining == '0':
                        reset_time = response.headers.get('X-RateLimit-Reset', '')
                        raise GitHubAPIError(
                            f"GitHub API rate limit exceeded. "
                            f"Please try again later or add a GitHub token for higher limits."
                        )
                    raise GitHubAPIError("Access to repository denied.")
                
                response.raise_for_status()
                data = response.json()
                
                logger.info(f"Successfully fetched repository: {owner}/{repo}")
                return self._transform_github_data(data)
        
        except httpx.TimeoutException:
            logger.error(f"GitHub API timeout for {owner}/{repo}")
            raise GitHubAPIError("GitHub API request timed out. Please try again.")
        
        except httpx.ConnectError:
            logger.error(f"Failed to connect to GitHub API")
            raise GitHubAPIError("Failed to connect to GitHub API. Please check your network.")
        
        except (InvalidRepositoryURLError, GitHubAPIError):
            raise
        
        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API HTTP error: {e.response.status_code}")
            raise GitHubAPIError(f"GitHub API returned error: {e.response.status_code}")
        
        except Exception as e:
            logger.error(f"Unexpected error fetching repository: {str(e)}")
            raise GitHubAPIError("Failed to fetch repository from GitHub")
    
    def _transform_github_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform GitHub API response to internal schema.
        
        Args:
            data: Raw GitHub API response
        
        Returns:
            Transformed data matching Repository model
        """
        return {
            "github_id": data["id"],
            "owner": data["owner"]["login"],
            "name": data["name"],
            "full_name": data["full_name"],
            "description": data.get("description"),
            "url": data["html_url"],
            "homepage": data.get("homepage") or None,
            "language": data.get("language"),
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "watchers": data.get("watchers_count", 0),
            "open_issues": data.get("open_issues_count", 0),
            "size": data.get("size", 0),
            "is_fork": data.get("fork", False),
            "is_archived": data.get("archived", False),
            "is_private": data.get("private", False),
            "github_created_at": self._parse_datetime(data.get("created_at")),
            "github_updated_at": self._parse_datetime(data.get("updated_at")),
            "github_pushed_at": self._parse_datetime(data.get("pushed_at"))
        }
    
    def _parse_datetime(self, dt_str: str | None) -> datetime | None:
        """Parse GitHub ISO datetime string to Python datetime."""
        if not dt_str:
            return None
        try:
            return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return None
    
    async def check_api_health(self) -> bool:
        """
        Check if GitHub API is accessible.
        
        Returns:
            True if API is healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(
                    f"{self.base_url}/rate_limit",
                    headers=self._get_headers()
                )
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"GitHub API health check failed: {str(e)}")
            return False
