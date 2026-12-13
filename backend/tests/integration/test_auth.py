import bcrypt
from datetime import datetime, timezone

import jwt
import pytest

from app.core.security import ALGORITHM, SECRET_KEY
from app.models import User


def test_register_returns_201_without_password_hash(client, db_session):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "New User",
            "email": "  New.User@Example.COM  ",
            "password": "valid-password",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert "password_hash" not in body
    assert "password" not in body


def test_duplicate_email_and_case_variant_return_409(client):
    first = client.post(
        "/api/auth/register",
        json={
            "name": "First User",
            "email": "unique@example.com",
            "password": "valid-password",
        },
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/auth/register",
        json={
            "name": "Second User",
            "email": " UNIQUE@EXAMPLE.COM ",
            "password": "another-password",
        },
    )
    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": "No Email", "password": "valid-password"},
        {"name": "No Password", "email": "person@example.com"},
        {"email": "person@example.com", "password": "valid-password"},
        {"name": "Bad", "email": "   ", "password": "valid-password"},
        {"name": "Bad", "email": "not-an-email", "password": "valid-password"},
        {"name": "Short", "email": "short@example.com", "password": "1234567"},
        {"name": "Long", "email": "long@example.com", "password": "a" * 73},
    ],
)
def test_register_rejects_missing_or_invalid_fields(client, payload):
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 422


def test_role_field_is_ignored_and_user_role_is_stored(client, db_session):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Regular User",
            "email": "role@example.com",
            "password": "valid-password",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "user"

    db = db_session()
    try:
        user = db.query(User).filter(User.email == "role@example.com").one()
        assert user.role == "user"
    finally:
        db.close()


def test_password_is_hashed_not_stored_as_plaintext(client, db_session):
    password = "plaintext-secret"
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Secure User",
            "email": "secure@example.com",
            "password": password,
        },
    )

    assert response.status_code == 201

    db = db_session()
    try:
        user = db.query(User).filter(User.email == "secure@example.com").one()
        assert user.password_hash != password
        assert bcrypt.checkpw(
            password.encode("utf-8"),
            user.password_hash.encode("utf-8"),
        )
    finally:
        db.close()


def test_login_returns_token_with_user_id_and_expiry(client, db_session):
    register_response = client.post(
        "/api/auth/register",
        json={
            "name": "Login User",
            "email": "login@example.com",
            "password": "login-password",
        },
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    response = client.post(
        "/api/auth/login",
        json={
            "email": "login@example.com",
            "password": "login-password",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"

    claims = jwt.decode(
        body["access_token"],
        SECRET_KEY,
        algorithms=[ALGORITHM],
    )
    assert claims["sub"] == str(user_id)
    assert isinstance(claims["exp"], int)
    assert claims["exp"] > int(datetime.now(timezone.utc).timestamp())


def test_wrong_password_and_unknown_email_return_identical_401(client):
    register_response = client.post(
        "/api/auth/register",
        json={
            "name": "Existing User",
            "email": "existing@example.com",
            "password": "correct-password",
        },
    )
    assert register_response.status_code == 201

    wrong_password = client.post(
        "/api/auth/login",
        json={
            "email": "existing@example.com",
            "password": "wrong-password",
        },
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "correct-password",
        },
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_login_normalizes_uppercase_email(client):
    register_response = client.post(
        "/api/auth/register",
        json={
            "name": "Case User",
            "email": "case@example.com",
            "password": "case-password",
        },
    )
    assert register_response.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={
            "email": "  CASE@EXAMPLE.COM  ",
            "password": "case-password",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "person@example.com"},
        {"password": "valid-password"},
    ],
)
def test_login_rejects_missing_fields(client, payload):
    response = client.post("/api/auth/login", json=payload)
    assert response.status_code == 422
