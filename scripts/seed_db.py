"""Initial database seeding script creating tables and predefined users."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.repositories import UserRepository

DEFAULT_USERS = [
    ("alice", "alice123"),
    ("bob", "bob123"),
    ("admin", "admin123"),
]

def seed_database() -> None:
    """Create all database tables and insert predefined users if absent."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        repo = UserRepository(db)
        for username, password in DEFAULT_USERS:
            if repo.get_by_username(username) is None:
                repo.create(
                    username=username,
                    password_hash=hash_password(password),
                )
                print(f"Created user: {username}")
            else:
                print(f"User already exists: {username}")


if __name__ == "__main__":
    seed_database()
