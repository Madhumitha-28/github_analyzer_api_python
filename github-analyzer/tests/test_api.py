"""
Integration tests for API endpoints.
Tests the full request/response cycle with mocked external dependencies.
"""

import pytest
from unittest.mock import AsyncMock, patch


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Test health check returns correct status."""
        with patch('app.main.GitHubService.check_api_health', new_callable=AsyncMock) as mock_health:
            mock_health.return_value = True
            
            response = await client.get("/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert data["database"] == "connected"
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data


class TestRepositoryEndpoints:
    """Tests for repository CRUD endpoints."""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_repository_success(self, client, mock_github_response):
        """Test successful repository creation."""
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            # Setup mock
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(mock_github_response)
            
            response = await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
            
            assert response.status_code == 201
            data = response.json()
            assert data["full_name"] == "fastapi/fastapi"
            assert data["owner"] == "fastapi"
            assert data["stars"] == 75000
            assert "id" in data
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_repository_invalid_url(self, client):
        """Test repository creation with invalid URL."""
        response = await client.post(
            "/api/v1/repositories",
            json={"repo_url": "https://gitlab.com/owner/repo"}
        )
        
        assert response.status_code == 422
        data = response.json()
        assert "error" in data or "detail" in data
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_repository_missing_url(self, client):
        """Test repository creation with missing URL."""
        response = await client.post(
            "/api/v1/repositories",
            json={}
        )
        
        assert response.status_code == 422
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_create_repository_not_found_on_github(self, client):
        """Test repository creation when repo doesn't exist on GitHub."""
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.exceptions import InvalidRepositoryURLError
            mock_fetch.side_effect = InvalidRepositoryURLError("Repository not found")
            
            response = await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/nonexistent/repo"}
            )
            
            assert response.status_code == 422
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_repositories_empty(self, client):
        """Test listing repositories when empty."""
        response = await client.get("/api/v1/repositories")
        
        assert response.status_code == 200
        data = response.json()
        assert data["repositories"] == []
        assert data["total"] == 0
        assert data["page"] == 1
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_repositories_with_data(self, client, mock_github_response):
        """Test listing repositories with data."""
        # First create a repository
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(mock_github_response)
            
            await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
        
        # Then list
        response = await client.get("/api/v1/repositories")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["repositories"]) == 1
        assert data["repositories"][0]["full_name"] == "fastapi/fastapi"
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_repositories_pagination(self, client):
        """Test repository listing pagination parameters."""
        response = await client.get(
            "/api/v1/repositories",
            params={"page": 2, "page_size": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 2
        assert data["page_size"] == 5
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_list_repositories_filter_by_language(self, client, mock_github_response):
        """Test filtering repositories by language."""
        # Create a repository
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(mock_github_response)
            
            await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
        
        # Filter by Python
        response = await client.get(
            "/api/v1/repositories",
            params={"language": "Python"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        
        # Filter by JavaScript (should be empty)
        response = await client.get(
            "/api/v1/repositories",
            params={"language": "JavaScript"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_get_repository_success(self, client, mock_github_response):
        """Test getting a specific repository."""
        # Create repository first
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(mock_github_response)
            
            create_response = await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
            repo_id = create_response.json()["id"]
        
        # Get repository
        response = await client.get(f"/api/v1/repositories/{repo_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == repo_id
        assert data["full_name"] == "fastapi/fastapi"
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_get_repository_not_found(self, client):
        """Test getting non-existent repository."""
        response = await client.get("/api/v1/repositories/99999")
        
        assert response.status_code == 404
        data = response.json()
        assert "error" in data or "detail" in data
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_update_repository_success(self, client, mock_github_response):
        """Test updating a repository."""
        # Create repository
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(mock_github_response)
            
            create_response = await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
            repo_id = create_response.json()["id"]
        
        # Update repository (refresh from GitHub)
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            # Simulate updated data
            updated_response = mock_github_response.copy()
            updated_response["stargazers_count"] = 80000
            
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(updated_response)
            
            response = await client.put(
                f"/api/v1/repositories/{repo_id}",
                json={"refresh": True}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert data["stars"] == 80000
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_update_repository_not_found(self, client):
        """Test updating non-existent repository."""
        response = await client.put(
            "/api/v1/repositories/99999",
            json={"refresh": True}
        )
        
        assert response.status_code == 404
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_delete_repository_success(self, client, mock_github_response):
        """Test deleting a repository."""
        # Create repository
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.services.github_service import GitHubService
            service = GitHubService()
            mock_fetch.return_value = service._transform_github_data(mock_github_response)
            
            create_response = await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
            repo_id = create_response.json()["id"]
        
        # Delete repository
        response = await client.delete(f"/api/v1/repositories/{repo_id}")
        
        assert response.status_code == 204
        
        # Verify deleted
        get_response = await client.get(f"/api/v1/repositories/{repo_id}")
        assert get_response.status_code == 404
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_delete_repository_not_found(self, client):
        """Test deleting non-existent repository."""
        response = await client.delete("/api/v1/repositories/99999")
        
        assert response.status_code == 404


class TestErrorHandling:
    """Tests for error handling."""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_github_api_error(self, client):
        """Test GitHub API error handling."""
        with patch('app.services.repository_service.GitHubService.fetch_repository', new_callable=AsyncMock) as mock_fetch:
            from app.exceptions import GitHubAPIError
            mock_fetch.side_effect = GitHubAPIError("API unavailable")
            
            response = await client.post(
                "/api/v1/repositories",
                json={"repo_url": "https://github.com/fastapi/fastapi"}
            )
            
            assert response.status_code == 503
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_validation_error_response_format(self, client):
        """Test validation error response format."""
        response = await client.post(
            "/api/v1/repositories",
            json={"repo_url": "invalid-url"}
        )
        
        assert response.status_code == 422
        data = response.json()
        # Should have structured error response
        assert "detail" in data or "errors" in data or "error" in data
