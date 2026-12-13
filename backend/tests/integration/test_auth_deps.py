from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import Depends

from app.api.deps import get_current_user, require_admin
from app.core.security import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
)
from app.main import app
from app.models import User
from tests.factories import create_user


@pytest.fixture
def throwaway_auth_routes():
    @app.get("/test/protected")
    def protected_route(user: User = Depends(get_current_user)) -> dict:
        return {"id": user.id, "role": user.role}

    @app.get("/test/admin")
    def admin_route(user: User = Depends(require_admin)) -> dict:
        return {"id": user.id, "role": user.role}

    yield

    app.router.routes[:] = [
        route
        for route in app.router.routes
        if getattr(route, "path", None) not in {
            "/test/protected",
            "/test/admin",
        }
    ]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("authorization", [None, "Bearer malformed-token"])
def test_missing_or_malformed_token_returns_401(
    client,
    throwaway_auth_routes,
    authorization,
):
    headers = {}
    if authorization is not None:
        headers["Authorization"] = authorization

    response = client.get("/test/protected", headers=headers)

    assert response.status_code == 401


def test_expired_token_returns_401(client, throwaway_auth_routes):
    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {
            "sub": "999",
            "iat": now - timedelta(hours=2),
            "exp": now - timedelta(hours=1),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/test/protected",
        headers=auth_header(expired),
    )

    assert response.status_code == 401


def test_tampered_token_returns_401(client, throwaway_auth_routes, db_session):
    user = create_user(db_session())
    token = create_access_token(user.id, datetime.now(timezone.utc))
    tampered = f"{token[:-1]}{'a' if token[-1] != 'a' else 'b'}"

    response = client.get(
        "/test/protected",
        headers=auth_header(tampered),
    )

    assert response.status_code == 401


def test_deleted_user_token_returns_401(client, throwaway_auth_routes, db_session):
    db = db_session()
    user = create_user(db)
    token = create_access_token(user.id, datetime.now(timezone.utc))
    user_id = user.id

    db.delete(user)
    db.commit()
    db.close()

    response = client.get(
        "/test/protected",
        headers=auth_header(token),
    )

    assert response.status_code == 401
    assert user_id is not None


def test_non_admin_returns_403(client, throwaway_auth_routes, db_session):
    user = create_user(db_session(), role="user")
    token = create_access_token(user.id, datetime.now(timezone.utc))

    response = client.get(
        "/test/admin",
        headers=auth_header(token),
    )

    assert response.status_code == 403


def test_role_is_loaded_from_database_for_each_request(
    client,
    throwaway_auth_routes,
    db_session,
):
    db = db_session()
    user = create_user(db, role="user")
    token = create_access_token(user.id, datetime.now(timezone.utc))

    before = client.get(
        "/test/admin",
        headers=auth_header(token),
    )
    assert before.status_code == 403

    user.role = "admin"
    db.commit()

    after = client.get(
        "/test/admin",
        headers=auth_header(token),
    )
    assert after.status_code == 200
    assert after.json()["role"] == "admin"
