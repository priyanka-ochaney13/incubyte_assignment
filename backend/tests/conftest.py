from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.clock import Clock, get_clock
from app.core.database import Base, get_db
from app.main import app
from app.models import Booking, Event, User


class FrozenClock:
    def __init__(self, initial_time: datetime) -> None:
        self.current_time = initial_time

    def now(self) -> datetime:
        return self.current_time

    def set(self, value: datetime) -> None:
        self.current_time = value


@pytest.fixture
def frozen_clock() -> Generator[FrozenClock, None, None]:
    clock = FrozenClock(datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc))
    app.dependency_overrides[get_clock] = lambda: clock
    yield clock
    app.dependency_overrides.pop(get_clock, None)


@pytest.fixture
def db_session(tmp_path: Path):
    db_path = tmp_path / "factories.db"
    test_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def set_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=test_engine)

    sessions = []

    def open_session():
        db = TestSessionLocal()
        sessions.append(db)
        return db

    yield open_session

    for db in sessions:
        db.close()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
    db_path.unlink(missing_ok=True)


@pytest.fixture
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    db_path = tmp_path / "test.db"
    test_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(test_engine, "connect")
    def set_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
    db_path.unlink(missing_ok=True)
