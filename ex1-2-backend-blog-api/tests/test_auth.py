import pytest

from app.errors import APIError


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_register_success(client, register_user):
    response = register_user()
    assert response.status_code == 201
    data = response.get_json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
    assert "password" not in data


def test_register_duplicate_email(client, register_user):
    register_user()
    response = register_user(username="other", email="test@example.com")
    assert response.status_code == 409
    assert "Email already registered" in response.get_json()["message"]


def test_register_duplicate_username(client, register_user):
    register_user()
    response = register_user(username="testuser", email="other@example.com")
    assert response.status_code == 409
    assert "Username already taken" in response.get_json()["message"]


def test_register_validation_error(client):
    response = client.post(
        "/api/auth/register",
        json={"username": "ab", "email": "bad", "password": "short"},
    )
    assert response.status_code == 422


def test_login_success(client, register_user):
    register_user()
    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "secret123"},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"


def test_login_invalid_credentials(client, register_user):
    register_user()
    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_inactive_user(client, register_user, app):
    register_user()
    from app.models import User

    user = User.query.filter_by(email="test@example.com").first()
    user.is_active = False
    from app.extensions import db

    db.session.commit()

    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "secret123"},
    )
    assert response.status_code == 403


def test_me_requires_auth(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_success(client, auth_headers, user):
    response = client.get("/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.get_json()["id"] == user.id


def test_refresh_token(client, refresh_token):
    response = client.post(
        "/api/auth/refresh",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )
    assert response.status_code == 200
    assert response.get_json()["access_token"]


def test_refresh_requires_refresh_token(client, auth_token):
    response = client.post(
        "/api/auth/refresh",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 401


def test_get_current_user_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401


def test_get_current_user_inactive(client, register_user, app):
    register_user()
    from app.extensions import db
    from app.models import User

    login = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "secret123"},
    )
    token = login.get_json()["access_token"]

    user = User.query.filter_by(email="test@example.com").first()
    user.is_active = False
    db.session.commit()

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
