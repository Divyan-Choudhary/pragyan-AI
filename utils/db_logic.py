"""
Database Logic Module for QR Sandbox

Handles all database operations for storing and retrieving generated applications.
Uses SQLAlchemy ORM with SQLite for persistent storage.
"""

import logging
import os
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from contextlib import contextmanager

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, func, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database setup
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_PATH = os.path.join(DATA_DIR, 'sandbox_memory.db')

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

# SQLAlchemy setup
engine = create_engine(
    f'sqlite:///{DB_PATH}',
    echo=False,
    connect_args={'check_same_thread': False}  # Allow multi-threading
)
Base = declarative_base()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

MAX_PROMPT_LENGTH = 5000


@dataclass
class AppRecord:
    """Data class for application records."""
    id: int
    prompt: str
    code: str
    status: str
    created_at: datetime

    def to_dict(self) -> Dict[str, Any]:
        """Convert AppRecord instance to dictionary."""
        return {
            'id': self.id,
            'prompt': self.prompt,
            'code': self.code,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }

# Database Model


class SavedApp(Base):
    """SQLAlchemy model for saved applications."""
    __tablename__ = 'apps'

    id = Column(Integer, primary_key=True, autoincrement=True)
    prompt = Column(String(MAX_PROMPT_LENGTH), nullable=False, index=True)
    code = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="Success", index=True)
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True)

    def to_dict(self) -> Dict[str, Any]:
        """Convert model instance to dictionary."""
        return {
            'id': self.id,
            'prompt': self.prompt,
            'code': self.code,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


class AppRun(Base):
    """SQLAlchemy model for generated app runtime metadata."""
    __tablename__ = 'app_runs'
    __table_args__ = (UniqueConstraint('app_id', name='uq_apprun_app_id'),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    app_id = Column(String(64), nullable=False, unique=True, index=True)
    prompt = Column(String(MAX_PROMPT_LENGTH), nullable=True)
    app_dir = Column(String(1024), nullable=False)
    requirements = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default='running', index=True)
    diagnostics = Column(Text, nullable=True)
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True)
    last_used_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True)
    finished_at = Column(DateTime, nullable=True, index=True)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'app_id': self.app_id,
            'prompt': self.prompt,
            'app_dir': self.app_dir,
            'requirements': self.requirements,
            'status': self.status,
            'diagnostics': self.diagnostics,
            'created_at': self.created_at.isoformat(),
            'last_used_at': self.last_used_at.isoformat(),
            'finished_at': self.finished_at.isoformat() if self.finished_at else None,
        }


# Create tables
Base.metadata.create_all(bind=engine)


@contextmanager
def get_db_session():
    """
    Context manager for database sessions.
    Ensures proper session handling and cleanup.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database session error: {e}")
        raise
    finally:
        session.close()


class DatabaseService:
    """Service class for database operations."""

    @staticmethod
    def save_app(
            user_prompt: str,
            generated_code: str,
            status: str = "Success") -> bool:
        """
        Save a new application to the database.

        Args:
            user_prompt: The user's request prompt
            generated_code: The AI-generated code
            status: Status of the generation ("Success", "Failed", etc.)

        Returns:
            bool: True if saved successfully, False otherwise
        """
        try:
            with get_db_session() as session:
                # Validate input lengths
                if len(user_prompt) > MAX_PROMPT_LENGTH:
                    user_prompt = user_prompt[:MAX_PROMPT_LENGTH - 3] + "..."

                new_app = SavedApp(
                    prompt=user_prompt,
                    code=generated_code,
                    status=status
                )
                session.add(new_app)

                logger.info(f"Successfully saved app: {user_prompt[:30]}...")
                return True

        except SQLAlchemyError as e:
            logger.error(f"Database error saving app: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error saving app: {e}")
            return False

    @staticmethod
    def get_recent_apps(limit: int = 10) -> List[AppRecord]:
        """
        Retrieve recent applications from the database.

        Args:
            limit: Maximum number of records to return

        Returns:
            List of AppRecord objects
        """
        try:
            with get_db_session() as session:
                apps = session.query(SavedApp)\
                    .order_by(SavedApp.created_at.desc())\
                    .limit(limit)\
                    .all()

                return [
                    AppRecord(
                        id=app.id,
                        prompt=app.prompt,
                        code=app.code,
                        status=app.status,
                        created_at=app.created_at
                    )
                    for app in apps
                ]

        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving apps: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error retrieving apps: {e}")
            return []

    @staticmethod
    def save_run(
        app_id: str,
        app_dir: str,
        requirements: str,
        prompt: Optional[str] = None,
        status: str = "running",
        diagnostics: Optional[str] = None,
    ) -> bool:
        """Persist generated app runtime metadata."""
        try:
            with get_db_session() as session:
                existing = session.query(AppRun).filter(
                    AppRun.app_id == app_id).first()
                if existing:
                    existing.prompt = prompt or existing.prompt
                    existing.app_dir = app_dir
                    existing.requirements = requirements
                    existing.status = status
                    existing.diagnostics = diagnostics
                    existing.last_used_at = datetime.utcnow()
                    if status != 'running':
                        existing.finished_at = datetime.utcnow()
                else:
                    new_run = AppRun(
                        app_id=app_id,
                        prompt=prompt,
                        app_dir=app_dir,
                        requirements=requirements,
                        status=status,
                        diagnostics=diagnostics,
                        last_used_at=datetime.utcnow(),
                    )
                    session.add(new_run)
                return True
        except SQLAlchemyError as e:
            logger.error(f"Database error saving run: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error saving run: {e}")
            return False

    @staticmethod
    def update_run_status(
            app_id: str,
            status: str,
            diagnostics: Optional[str] = None) -> bool:
        try:
            with get_db_session() as session:
                run = session.query(AppRun).filter(
                    AppRun.app_id == app_id).first()
                if not run:
                    logger.warning(f"Run record not found for app_id={app_id}")
                    return False
                run.status = status
                if diagnostics is not None:
                    run.diagnostics = diagnostics
                run.last_used_at = datetime.utcnow()
                if status != 'running' and run.finished_at is None:
                    run.finished_at = datetime.utcnow()
                return True
        except SQLAlchemyError as e:
            logger.error(f"Database error updating run status: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error updating run status: {e}")
            return False

    @staticmethod
    def get_run(app_id: str) -> Optional[AppRecord]:
        try:
            with get_db_session() as session:
                run = session.query(AppRun).filter(
                    AppRun.app_id == app_id).first()
                if not run:
                    return None
                return AppRecord(
                    id=run.id,
                    prompt=run.prompt or "",
                    code="",
                    status=run.status,
                    created_at=run.created_at,
                )
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving run: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error retrieving run: {e}")
            return None

    @staticmethod
    def list_runs(status: Optional[str] = None,
                  limit: int = 20) -> List[Dict[str, Any]]:
        try:
            with get_db_session() as session:
                query = session.query(AppRun)
                if status:
                    query = query.filter(AppRun.status == status)
                runs = query.order_by(
                    AppRun.created_at.desc()).limit(limit).all()
                return [run.to_dict() for run in runs]
        except SQLAlchemyError as e:
            logger.error(f"Database error listing runs: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error listing runs: {e}")
            return []

    @staticmethod
    def delete_run(app_id: str) -> bool:
        try:
            with get_db_session() as session:
                deleted = session.query(AppRun).filter(
                    AppRun.app_id == app_id).delete()
                return deleted > 0
        except SQLAlchemyError as e:
            logger.error(f"Database error deleting run: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error deleting run: {e}")
            return False

    @staticmethod
    def cleanup_stale_runs(max_age_hours: int = 24) -> List[Dict[str, str]]:
        """Remove stale runs older than the configured age and return run metadata removed."""
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)
        try:
            with get_db_session() as session:
                stale_runs = session.query(AppRun).filter(
                    AppRun.last_used_at < cutoff,
                    AppRun.status != 'running'
                ).all()
                removed = [{
                    'app_id': run.app_id,
                    'app_dir': run.app_dir,
                } for run in stale_runs]
                for run in stale_runs:
                    session.delete(run)
                return removed
        except SQLAlchemyError as e:
            logger.error(f"Database error cleaning stale runs: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error cleaning stale runs: {e}")
            return []

    @staticmethod
    def get_app_stats() -> Dict[str, Any]:
        """
        Get database statistics.

        Returns:
            Dictionary with various statistics
        """
        try:
            with get_db_session() as session:
                total_apps = session.query(func.count(SavedApp.id)).scalar()
                success_count = session.query(func.count(SavedApp.id))\
                    .filter(SavedApp.status == "Success").scalar()
                failed_count = session.query(func.count(SavedApp.id))\
                    .filter(SavedApp.status == "Failed").scalar()

                return {
                    'total_apps': total_apps or 0,
                    'success_count': success_count or 0,
                    'failed_count': failed_count or 0,
                    'success_rate': (
                        success_count
                        / total_apps
                        * 100
                    ) if total_apps > 0 else 0}

        except SQLAlchemyError as e:
            logger.error(f"Database error getting stats: {e}")
            return {
                'total_apps': 0,
                'success_count': 0,
                'failed_count': 0,
                'success_rate': 0}
        except Exception as e:
            logger.error(f"Unexpected error getting stats: {e}")
            return {
                'total_apps': 0,
                'success_count': 0,
                'failed_count': 0,
                'success_rate': 0}

    @staticmethod
    def clear_all_data() -> bool:
        """
        Clear all application data from the database.

        Returns:
            bool: True if cleared successfully, False otherwise
        """
        try:
            with get_db_session() as session:
                deleted_count = session.query(SavedApp).delete()
                logger.warning(
                    f"Cleared {deleted_count} applications from database")
                return True

        except SQLAlchemyError as e:
            logger.error(f"Database error clearing data: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error clearing data: {e}")
            return False

    @staticmethod
    def search_apps(query: str, limit: int = 10) -> List[AppRecord]:
        """
        Search applications by prompt content.

        Args:
            query: Search query string
            limit: Maximum number of results

        Returns:
            List of matching AppRecord objects
        """
        try:
            with get_db_session() as session:
                apps = session.query(SavedApp)\
                    .filter(SavedApp.prompt.contains(query))\
                    .order_by(SavedApp.created_at.desc())\
                    .limit(limit)\
                    .all()

                return [
                    AppRecord(
                        id=app.id,
                        prompt=app.prompt,
                        code=app.code,
                        status=app.status,
                        created_at=app.created_at
                    )
                    for app in apps
                ]

        except SQLAlchemyError as e:
            logger.error(f"Database error searching apps: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error searching apps: {e}")
            return []


# Global service instance
_db_service = DatabaseService()

# Legacy functions for backward compatibility


def save_to_db(
        user_prompt: str,
        generated_code: str,
        status: str = "Success") -> bool:
    """
    Legacy function for backward compatibility.
    Use DatabaseService.save_app() for new code.
    """
    return _db_service.save_app(user_prompt, generated_code, status)


def get_all_history() -> List[SavedApp]:
    """
    Legacy function for backward compatibility.
    Use DatabaseService.get_recent_apps() for new code.
    """
    records = _db_service.get_recent_apps()
    # Convert back to SavedApp objects for compatibility
    return [
        SavedApp(
            id=record.id,
            prompt=record.prompt,
            code=record.code,
            status=record.status,
            created_at=record.created_at
        )
        for record in records
    ]

# New public wrapper for recent apps (fix import error)


def get_recent_apps(limit: int = 10) -> List[AppRecord]:
    """Retrieve recent applications.

    This wrapper forwards to the DatabaseService implementation and is
    provided to satisfy direct imports from ``utils.db_logic``.
    """
    try:
        return _db_service.get_recent_apps(limit)
    except Exception as e:
        logger.error(f"Failed to get recent apps: {e}")
        return []


def clear_memory() -> bool:
    """
    Legacy function for backward compatibility.
    Use DatabaseService.clear_all_data() for new code.
    """
    return _db_service.clear_all_data()
