"""
Repository Service.
Handles business logic for repository operations.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Optional
from app.models.repository import Repository
from app.schemas.repository import RepositoryCreate, RepositoryUpdate
from app.services.github_service import GitHubService
from app.exceptions import RepositoryNotFoundError
import logging

logger = logging.getLogger(__name__)


class RepositoryService:
    """
    Service layer for repository CRUD operations.
    
    Responsibilities:
    - Create new repository analysis (with GitHub API integration)
    - Retrieve repository data from database
    - Update/refresh repository data
    - Delete repository records
    - Handle pagination and filtering
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.github_service = GitHubService()
    
    async def create_repository(self, repo_data: RepositoryCreate) -> Repository:
        """
        Analyze a new repository by fetching data from GitHub and storing it.
        
        Args:
            repo_data: Repository creation request with GitHub URL
        
        Returns:
            Created repository record with GitHub data
        
        Note:
            If repository already exists, returns the existing record
        """
        owner, repo_name = repo_data.owner_and_repo
        
        # Check if repository already exists
        existing = await self._get_by_full_name(f"{owner}/{repo_name}")
        if existing:
            logger.info(f"Repository {owner}/{repo_name} already exists (id={existing.id})")
            return existing
        
        # Fetch data from GitHub API
        github_data = await self.github_service.fetch_repository(owner, repo_name)
        
        # Create repository record
        repository = Repository(**github_data)
        self.db.add(repository)
        await self.db.commit()
        await self.db.refresh(repository)
        
        logger.info(f"Created repository analysis: {repository.full_name} (id={repository.id})")
        return repository
    
    async def get_repository(self, repo_id: int) -> Repository:
        """
        Get repository by ID.
        
        Args:
            repo_id: Repository ID
        
        Returns:
            Repository record
        
        Raises:
            RepositoryNotFoundError: If repository not found
        """
        result = await self.db.execute(
            select(Repository).where(Repository.id == repo_id)
        )
        repository = result.scalar_one_or_none()
        
        if not repository:
            raise RepositoryNotFoundError(f"Repository with id {repo_id} not found")
        
        return repository
    
    async def list_repositories(
        self,
        skip: int = 0,
        limit: int = 10,
        language: Optional[str] = None,
        owner: Optional[str] = None
    ) -> tuple[list[Repository], int]:
        """
        Get paginated list of repositories with optional filtering.
        
        Args:
            skip: Number of records to skip (for pagination)
            limit: Maximum records to return
            language: Filter by programming language
            owner: Filter by repository owner
        
        Returns:
            Tuple of (repositories list, total count)
        """
        # Build base queries
        query = select(Repository)
        count_query = select(func.count()).select_from(Repository)
        
        # Apply filters
        if language:
            query = query.where(Repository.language == language)
            count_query = count_query.where(Repository.language == language)
        
        if owner:
            query = query.where(Repository.owner == owner)
            count_query = count_query.where(Repository.owner == owner)
        
        # Get total count
        total = await self.db.scalar(count_query) or 0
        
        # Get repositories with pagination and ordering
        query = query.offset(skip).limit(limit).order_by(desc(Repository.stars))
        result = await self.db.execute(query)
        repositories = list(result.scalars().all())
        
        logger.debug(f"Listed {len(repositories)} repositories (total: {total})")
        return repositories, total
    
    async def update_repository(
        self,
        repo_id: int,
        update_data: RepositoryUpdate
    ) -> Repository:
        """
        Update repository data, optionally refreshing from GitHub.
        
        Args:
            repo_id: Repository ID
            update_data: Update configuration
        
        Returns:
            Updated repository record
        
        Raises:
            RepositoryNotFoundError: If repository not found
        """
        repository = await self.get_repository(repo_id)
        
        if update_data.refresh:
            # Fetch fresh data from GitHub
            github_data = await self.github_service.fetch_repository(
                repository.owner,
                repository.name
            )
            
            # Update all fields from GitHub
            for key, value in github_data.items():
                setattr(repository, key, value)
            
            await self.db.commit()
            await self.db.refresh(repository)
            
            logger.info(f"Refreshed repository: {repository.full_name} (id={repository.id})")
        
        return repository
    
    async def delete_repository(self, repo_id: int) -> None:
        """
        Delete repository analysis record.
        
        Args:
            repo_id: Repository ID
        
        Raises:
            RepositoryNotFoundError: If repository not found
        """
        repository = await self.get_repository(repo_id)
        
        full_name = repository.full_name
        await self.db.delete(repository)
        await self.db.commit()
        
        logger.info(f"Deleted repository: {full_name} (id={repo_id})")
    
    async def _get_by_full_name(self, full_name: str) -> Optional[Repository]:
        """Get repository by full name (owner/repo)."""
        result = await self.db.execute(
            select(Repository).where(Repository.full_name == full_name)
        )
        return result.scalar_one_or_none()
