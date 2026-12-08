from contextlib import contextmanager
from typing import Any, Dict, Optional

from src.config.database import SessionLocal


@contextmanager
def get_db_session():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class UserMemoryManager:
    """Small local SQLite profile store used only for optional demo personalization."""

    @staticmethod
    def create_memory(
        user_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Dict[str, Any]:
        from src.models.user_memory import UserMemory

        with get_db_session() as session:
            existing = session.query(UserMemory).filter(UserMemory.user_id == user_id).first()
            if existing:
                raise ValueError(f"User {user_id} already has a profile")
            memory = UserMemory(user_id=user_id, name=name, description=description)
            session.add(memory)
            session.flush()
            session.refresh(memory)
            return memory.to_dict()

    @staticmethod
    def get_memory_by_id(memory_id: int) -> Optional[Dict[str, Any]]:
        from src.models.user_memory import UserMemory

        with get_db_session() as session:
            memory = session.query(UserMemory).filter(UserMemory.id == memory_id).first()
            return memory.to_dict() if memory else None

    @staticmethod
    def get_memory_by_user(user_id: int) -> Optional[Dict[str, Any]]:
        from src.models.user_memory import UserMemory

        with get_db_session() as session:
            memory = session.query(UserMemory).filter(UserMemory.user_id == user_id).first()
            return memory.to_dict() if memory else None

    @staticmethod
    def update_memory(
        user_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        from src.models.user_memory import UserMemory

        with get_db_session() as session:
            memory = session.query(UserMemory).filter(UserMemory.user_id == user_id).first()
            if not memory:
                return None
            if name is not None:
                memory.name = name
            if description is not None:
                memory.description = description
            session.flush()
            session.refresh(memory)
            return memory.to_dict()

    @staticmethod
    def delete_memory(user_id: int) -> bool:
        from src.models.user_memory import UserMemory

        with get_db_session() as session:
            memory = session.query(UserMemory).filter(UserMemory.user_id == user_id).first()
            if not memory:
                return False
            session.delete(memory)
            return True
