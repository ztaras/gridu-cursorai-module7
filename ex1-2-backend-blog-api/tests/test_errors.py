import pytest
from marshmallow import ValidationError

from app.errors import APIError


def test_api_error_defaults():
    error = APIError("Something went wrong")
    assert error.status_code == 400
    assert error.message == "Something went wrong"
    assert error.errors == {}


def test_api_error_custom_status():
    error = APIError("Not found", status_code=404, errors={"id": ["invalid"]})
    assert error.status_code == 404
    assert error.errors == {"id": ["invalid"]}


def test_validation_error_handler(client):
    response = client.post(
        "/api/auth/register",
        json={"username": "x", "email": "not-an-email", "password": "short"},
    )
    assert response.status_code == 422
    assert "message" in response.get_json()


def test_search_validation_error(client):
    response = client.get("/api/search?per_page=200")
    assert response.status_code == 422
    data = response.get_json()
    assert "errors" in data


def test_not_found_handler(client):
    response = client.get("/nonexistent-route")
    assert response.status_code == 404


def test_method_not_allowed(client, published_post):
    response = client.patch(f"/api/posts/{published_post['id']}")
    assert response.status_code == 405


def test_api_error_handler(client, register_user):
    register_user()
    response = client.post(
        "/api/auth/register",
        json={"username": "other", "email": "test@example.com", "password": "secret123"},
    )
    assert response.status_code == 409
    assert "message" in response.get_json()


def test_user_password_hash(app):
    with app.app_context():
        from app.models import User

        user = User(username="pwuser", email="pw@example.com")
        user.set_password("secret123")
        assert user.check_password("secret123")
        assert not user.check_password("wrong")
