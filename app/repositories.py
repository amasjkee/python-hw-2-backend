"""Repository layer encapsulating all SQLAlchemy database queries."""

from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.models import AuthToken, TaskResult, TaskRun, User

class UserRepository:
    """Data access repository for User entities."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active database session."""
        self.db = db

    def get_by_username(self, username: str) -> User | None:
        """Return a user by username or None if not found."""
        stmt = select(User).where(User.username == username)
        return self.db.scalar(stmt)

    def create(self, username: str, password_hash: str) -> User:
        """Create and persist a new user."""
        user = User(username=username, password_hash=password_hash)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user


class TokenRepository:
    """Data access repository for AuthToken entities."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active database session."""
        self.db = db

    def create(
        self, user_id: int, token_value: str, expires_at: datetime
    ) -> AuthToken:
        """Store a newly generated authentication token."""
        token = AuthToken(
            user_id=user_id, token=token_value, expires_at=expires_at
        )
        self.db.add(token)
        self.db.commit()
        self.db.refresh(token)
        return token

    def get_valid_token(self, token_value: str) -> AuthToken | None:
        """Return an active non-expired token with its user, or None."""
        stmt = (
            select(AuthToken)
            .options(joinedload(AuthToken.user))
            .where(AuthToken.token == token_value)
        )
        token_obj = self.db.scalar(stmt)
        if token_obj is None:
            return None
        expires = token_obj.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            return None
        return token_obj


class TaskRunRepository:
    """Data access repository for TaskRun and TaskResult entities."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active database session."""
        self.db = db

    def create_run(
        self, user_id: int, task_type: str, params_json: str
    ) -> TaskRun:
        """Create a new task run record with pending status."""
        run = TaskRun(
            user_id=user_id,
            task_type=task_type,
            params_json=params_json,
            status="pending",
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def list_by_user(self, user_id: int) -> list[TaskRun]:
        """Return all task runs belonging to a specific user."""
        stmt = (
            select(TaskRun)
            .where(TaskRun.user_id == user_id)
            .order_by(TaskRun.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id_for_user(
        self, run_id: int, user_id: int
    ) -> TaskRun | None:
        """Return a task run with its result if owned by the given user."""
        stmt = (
            select(TaskRun)
            .options(joinedload(TaskRun.result))
            .where(TaskRun.id == run_id, TaskRun.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def get_by_id(self, run_id: int) -> TaskRun | None:
        """Return a task run by its primary key."""
        stmt = select(TaskRun).where(TaskRun.id == run_id)
        return self.db.scalar(stmt)

    def set_running(self, run_id: int) -> None:
        """Mark a task run as currently running."""
        run = self.get_by_id(run_id)
        if run is not None:
            run.status = "running"
            self.db.commit()

    def set_completed(
        self, run_id: int, result_json: str, file_path: str | None
    ) -> None:
        """Mark a task run as completed and persist its TaskResult."""
        run = self.get_by_id(run_id)
        if run is None:
            return
        run.status = "completed"
        run.finished_at = datetime.now(timezone.utc)
        result = TaskResult(
            run_id=run.id, result_json=result_json, file_path=file_path
        )
        self.db.add(result)
        self.db.commit()

    def set_failed(self, run_id: int, error_message: str) -> None:
        """Mark a task run as failed and save the error description."""
        run = self.get_by_id(run_id)
        if run is None:
            return
        run.status = "failed"
        run.error_message = error_message
        run.finished_at = datetime.now(timezone.utc)
        self.db.commit()
