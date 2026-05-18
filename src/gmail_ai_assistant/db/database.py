"""Database module with SQLAlchemy models for department-scoped deployment"""

import os
from datetime import datetime
from typing import AsyncGenerator, Optional
from sqlalchemy import (
    create_engine, Column, String, Integer, DateTime, Text, 
    JSON, ForeignKey, Boolean, Index, UniqueConstraint
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import NullPool

from ..config import settings

# === Database Engine Setup ===

def get_async_engine():
    """Create async database engine with pooling"""
    # Convert postgres:// to postgresql+asyncpg://
    db_url = settings.DATABASE_URL
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    
    return create_async_engine(
        db_url,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_pre_ping=True,  # Verify connections before use
        echo=settings.DEBUG,
    )

def get_sync_engine():
    """Create sync engine for migrations"""
    db_url = settings.DATABASE_URL
    # Use psycopg2 for sync operations (migrations)
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    
    return create_engine(
        db_url,
        poolclass=NullPool,  # No pooling for migrations
    )

# Create engines
async_engine = get_async_engine()
sync_engine = get_sync_engine()

# Session makers
AsyncSessionLocal = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)

# Base model
Base = declarative_base()

# === Department-Scoped Models ===

class Department(Base):
    """Department/scoped instance configuration"""
    __tablename__ = "departments"
    
    id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Configuration
    config = Column(JSON, default={})
    
    # Status
    is_active = Column(Boolean, default=True)
    
    __table_args__ = (
        Index("idx_dept_active", "is_active"),
    )

class User(Base):
    """User within a department"""
    __tablename__ = "users"
    
    id = Column(String(100), primary_key=True)  # email
    department_id = Column(String(50), ForeignKey("departments.id"), nullable=False)
    
    # Gmail tokens (encrypted at application level)
    gmail_credentials = Column(Text, nullable=True)
    gmail_token = Column(Text, nullable=True)
    token_updated_at = Column(DateTime, nullable=True)
    
    # Profile
    display_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # Rate limiting
    request_count = Column(Integer, default=0)
    request_window_start = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index("idx_user_dept", "department_id"),
        Index("idx_user_active", "department_id", "last_login"),
    )

class VoiceProfile(Base):
    """User voice analysis profile - stored per department"""
    __tablename__ = "voice_profiles"
    
    id = Column(String(100), primary_key=True)  # user_email
    department_id = Column(String(50), ForeignKey("departments.id"), nullable=False)
    
    # Voice characteristics
    common_phrases = Column(JSON, default=[])
    avg_sentence_length = Column(Integer, default=0)
    greeting_style = Column(String(255), nullable=True)
    sign_off = Column(String(255), nullable=True)
    formality_level = Column(String(20), default="professional")  # casual, professional, formal
    punctuation_style = Column(String(20), nullable=True)
    capitalization_habits = Column(String(20), nullable=True)
    emoji_usage = Column(Boolean, default=False)
    
    # Analysis metadata
    analyzed_emails_count = Column(Integer, default=0)
    last_analyzed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_voice_dept", "department_id"),
    )

class PriorityContact(Base):
    """Priority contacts per user/department"""
    __tablename__ = "priority_contacts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(100), ForeignKey("users.id"), nullable=False)
    department_id = Column(String(50), ForeignKey("departments.id"), nullable=False)
    
    contact_email = Column(String(100), nullable=False)
    contact_name = Column(String(100), nullable=True)
    priority_level = Column(Integer, default=3)  # 1-5, 5 = highest
    
    # Auto-detected or manually set
    is_auto_detected = Column(Boolean, default=False)
    detection_reason = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("user_id", "contact_email", name="uix_priority_contact"),
        Index("idx_priority_user", "user_id", "priority_level"),
    )

class WorkspaceContext(Base):
    """Workspace context mappings per department"""
    __tablename__ = "workspace_contexts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    department_id = Column(String(50), ForeignKey("departments.id"), nullable=False)
    
    # Context definitions
    term = Column(String(100), nullable=False)  # e.g., "sales report"
    actual_location = Column(String(255), nullable=False)  # e.g., "InfoMaker"
    alternative_locations = Column(JSON, default=[])
    typical_response_time = Column(String(50), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("department_id", "term", name="uix_workspace_term"),
    )

class DraftTemplate(Base):
    """Email draft templates/scenarios per department"""
    __tablename__ = "draft_templates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    department_id = Column(String(50), ForeignKey("departments.id"), nullable=False)
    
    # Template content
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    template_content = Column(Text, nullable=False)
    
    # Usage
    usage_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_template_dept", "department_id", "is_active"),
    )

class AuditLog(Base):
    """Audit log for compliance and debugging"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    department_id = Column(String(50), ForeignKey("departments.id"), nullable=False)
    user_id = Column(String(100), ForeignKey("users.id"), nullable=True)
    
    action = Column(String(50), nullable=False)  # "analyze_email", "create_draft", etc.
    resource_type = Column(String(50), nullable=True)  # "email", "draft", etc.
    resource_id = Column(String(100), nullable=True)
    
    details = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_audit_dept_time", "department_id", "created_at"),
        Index("idx_audit_user", "user_id", "created_at"),
    )

# === Database Utilities ===

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for FastAPI - async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

def get_sync_db() -> Session:
    """Get synchronous database session (for migrations, scripts)"""
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()

async def init_db():
    """Initialize database - create tables"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print(f"✅ Database initialized for department: {settings.DEPARTMENT_ID}")

def init_sync_db():
    """Synchronous database initialization"""
    Base.metadata.create_all(bind=sync_engine)
    print(f"✅ Database initialized (sync) for department: {settings.DEPARTMENT_ID}")
