"""
Unit tests for services.
Tests individual service components with mocked dependencies.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.services.github_service import GitHubService
from app.services.repository_service import RepositoryService
from app.schemas.repository import RepositoryCreate, RepositoryUpdate
from app.exceptions import GitHubAPIError, InvalidRepositoryURLError, RepositoryNotFoundError


class TestGitHubService:
    """Unit tests for GitHubService."""
    
    @pytest.fixture
    def github_service(self):
        """Create GitHubService instance."""
        return GitHubService()
    
    @pytest.mark.unit
    def test_transform_github_data(self, github_service, mock_github_response):
        """Test GitHub API response transformation."""
        result = github_service._transform_github_data(mock_github_response)
        
        assert result["github_id"] == 123456789
        assert result["owner"] == "fastapi"
        assert result["name"] == "fastapi"
        assert result["full_name"] == "fastapi/fastapi"
        assert result["stars"] == 75000
        assert result["forks"] == 6000
        assert result["language"] == "Python"
        assert result["is_fork"] is False
        assert result["is_archived"] is False
    
    @pytest.mark.unit
    def test_parse_datetime_valid(self, github_service):
        """Test parsing valid datetime string."""
        dt_str = "2024-01-01T12:00:00Z"
        result = github_service._parse_datetime(dt_str)
        
        assert result is not None
        assert isinstance(result, datetime)
    
    @pytest.mark.unit
    def test_parse_datetime_none(self, github_service):
        """Test parsing None datetime."""
        result = github_service._parse_datetime(None)
        assert result is None
    
    @pytest.mark.unit
    def test_parse_datetime_invalid(self, github_service):
        """Test parsing invalid datetime string."""
        result = github_service._parse_datetime("invalid-date")
        assert result is None
    
    @pytest.mark.unit
    def test_get_headers_without_token(self, github_service):
        """Test headers without authentication token."""
        github_service.token = None
        headers = github_service._get_headers()
        
        assert "Accept" in headers
        assert "User-Agent" in headers
        assert "Authorization" not in headers
    
    @pytest.mark.unit
    def test_get_headers_with_token(self, github_service):
        """Test headers with authentication token."""
        github_service.token = "test_token"
        headers = github_service._get_headers()
        
        assert headers["Authorization"] == "token test_token"
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_fetch_repository_success(self, github_service, mock_github_response):
        """Test successful repository fetch."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_github_response
            mock_response.raise_for_status = MagicMock()
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await github_service.fetch_repository("fastapi", "fastapi")
            
            assert result["full_name"] == "fastapi/fastapi"
            assert result["stars"] == 75000
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_fetch_repository_not_found(self, github_service):
        """Test repository not found error."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 404
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            with pytest.raises(InvalidRepositoryURLError):
                await github_service.fetch_repository("nonexistent", "repo")
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_check_api_health_success(self, github_service):
        """Test successful API health check."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await github_service.check_api_health()
            assert result is True
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_check_api_health_failure(self, github_service):
        """Test failed API health check."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=Exception("Connection failed")
            )
            
            result = await github_service.check_api_health()
            assert result is False


class TestRepositoryService:
    """Unit tests for RepositoryService."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_repository_new(self, test_db, mock_github_response):
        """Test creating a new repository."""
        with patch.object(GitHubService, 'fetch_repository', new_callable=AsyncMock) as mock_fetch:
            # Transform mock data
            service = RepositoryService(test_db)
            transformed_data = service.github_service._transform_github_data(mock_github_response)
            mock_fetch.return_value = transformed_data
            
            repo_data = RepositoryCreate(repo_url="https://github.com/fastapi/fastapi")
            result = await service.create_repository(repo_data)
            
            assert result.full_name == "fastapi/fastapi"
            assert result.stars == 75000
            assert result.id is not None
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_get_repository_not_found(self, test_db):
        """Test getting non-existent repository."""
        service = RepositoryService(test_db)
        
        with pytest.raises(RepositoryNotFoundError):
            await service.get_repository(99999)
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_list_repositories_empty(self, test_db):
        """Test listing repositories when database is empty."""
        service = RepositoryService(test_db)
        
        repositories, total = await service.list_repositories()
        
        assert repositories == []
        assert total == 0


class TestSchemaValidation:
    """Unit tests for Pydantic schema validation."""
    
    @pytest.mark.unit
    def test_repository_create_valid_url(self):
        """Test valid GitHub URL."""
        data = RepositoryCreate(repo_url="https://github.com/fastapi/fastapi")
        assert data.repo_url == "https://github.com/fastapi/fastapi"
    
    @pytest.mark.unit
    def test_repository_create_valid_url_with_www(self):
        """Test valid GitHub URL with www."""
        data = RepositoryCreate(repo_url="https://www.github.com/fastapi/fastapi")
        assert "github.com/fastapi/fastapi" in data.repo_url
    
    @pytest.mark.unit
    def test_repository_create_invalid_url(self):
        """Test invalid URL format."""
        with pytest.raises(ValueError):
            RepositoryCreate(repo_url="https://gitlab.com/owner/repo")
    
    @pytest.mark.unit
    def test_repository_create_invalid_format(self):
        """Test invalid GitHub URL format."""
        with pytest.raises(ValueError):
            RepositoryCreate(repo_url="https://github.com/onlyowner")
    
    @pytest.mark.unit
    def test_repository_create_empty_url(self):
        """Test empty URL."""
        with pytest.raises(ValueError):
            RepositoryCreate(repo_url="")
    
    @pytest.mark.unit
    def test_repository_create_owner_and_repo(self):
        """Test owner and repo extraction."""
        data = RepositoryCreate(repo_url="https://github.com/microsoft/vscode")
        owner, repo = data.owner_and_repo
        
        assert owner == "microsoft"
        assert repo == "vscode"
    
    @pytest.mark.unit
    def test_repository_update_default(self):
        """Test default update values."""
        data = RepositoryUpdate()
        assert data.refresh is True
    
    @pytest.mark.unit
    def test_repository_update_explicit(self):
        """Test explicit update values."""
        data = RepositoryUpdate(refresh=False)
        assert data.refresh is False
