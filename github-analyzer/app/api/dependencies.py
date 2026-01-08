"""
API Dependencies.
Provides dependency injection for services.
"""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.repository_service import RepositoryService


async def get_repository_service(
    db: AsyncSession = Depends(get_db)
) -> RepositoryService:
    """
    Dependency to get repository service instance.
    
    Injects database session into service.
    """
    return RepositoryService(db)
