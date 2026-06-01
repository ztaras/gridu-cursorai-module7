import pytest

from app.services.email_service import get_sent_emails


class TestAuth:
    def test_register_success(self, client):
        resp = client.post(
            "/api/auth/register",
            json={
                "name": "Jane Doe",
                "email": "jane@example.com",
                "password": "password123",
            },
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["email"] == "jane@example.com"
        assert data["role"] == "customer"
        assert "password" not in data

    def test_register_duplicate_email(self, client, customer_headers):
        resp = client.post(
            "/api/auth/register",
            json={
                "name": "Another",
                "email": "test@example.com",
                "password": "password123",
            },
        )
        assert resp.status_code == 409
        assert resp.get_json()["code"] == "CONFLICT"

    def test_login_success(self, client, customer_token):
        assert customer_token is not None

    def test_login_invalid_credentials(self, client):
        resp = client.post(
            "/api/auth/login",
            json={"email": "wrong@example.com", "password": "wrongpass"},
        )
        assert resp.status_code == 401
        assert resp.get_json()["code"] == "UNAUTHORIZED"

    def test_me_requires_auth(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_me_returns_user(self, client, customer_headers):
        resp = client.get("/api/auth/me", headers=customer_headers)
        assert resp.status_code == 200
        assert resp.get_json()["email"] == "test@example.com"

    def test_logout(self, client, customer_headers):
        resp = client.post("/api/auth/logout", headers=customer_headers)
        assert resp.status_code == 200

    def test_register_invalid_email(self, client):
        resp = client.post(
            "/api/auth/register",
            json={
                "name": "Bad Email",
                "email": "not-an-email",
                "password": "password123",
            },
        )
        assert resp.status_code in (400, 422)

    def test_password_hashed_with_bcrypt(self, app, client):
        client.post(
            "/api/auth/register",
            json={
                "name": "Hash Test",
                "email": "hash@example.com",
                "password": "password123",
            },
        )
        with app.app_context():
            from app.models import User

            user = User.query.filter_by(email="hash@example.com").first()
            assert user.password_hash.startswith("$2b$")
