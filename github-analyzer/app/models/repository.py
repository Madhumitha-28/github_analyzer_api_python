"""
Repository database model.
Stores analyzed GitHub repository data.
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Index, Text
from sqlalchemy.sql import func
from app.database import Base


class Repository(Base):
    """
    Repository database model.
    
    Stores GitHub repository information including:
    - Basic info (name, owner, description)
    - Statistics (stars, forks, watchers, issues)
    - Metadata (language, timestamps, flags)
    """
    __tablename__ = "repositories"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # GitHub identifiers
    github_id = Column(Integer, unique=True, nullable=False, index=True)
    owner = Column(String(255), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    full_name = Column(String(512), nullable=False, unique=True)
    
    # Repository details
    description = Column(Text, nullable=True)
    url = Column(String(512), nullable=False)
    homepage = Column(String(512), nullable=True)
    language = Column(String(100), nullable=True, index=True)
    
    # Statistics
    stars = Column(Integer, default=0)
    forks = Column(Integer, default=0)
    watchers = Column(Integer, default=0)
    open_issues = Column(Integer, default=0)
    size = Column(Integer, default=0)  # Size in KB
    
    # Metadata flags
    is_fork = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False, index=True)
    is_private = Column(Boolean, default=False)
    
    # GitHub timestamps
    github_created_at = Column(DateTime(timezone=True), nullable=True)
    github_updated_at = Column(DateTime(timezone=True), nullable=True)
    github_pushed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Local timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)
    
    # Composite indexes for common query patterns
    __table_args__ = (
        Index('idx_owner_name', 'owner', 'name'),
        Index('idx_language_stars', 'language', 'stars'),
        Index('idx_created_at', 'created_at'),
    )
    
    def __repr__(self) -> str:
        return f"<Repository(id={self.id}, full_name='{self.full_name}')>"
