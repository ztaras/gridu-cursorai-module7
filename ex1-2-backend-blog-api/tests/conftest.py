import pytest

from app.extensions import cache, db
from app.models import Category, Comment, Post, User


@pytest.fixture
def app():
    application = create_app("testing")
    ctx = application.app_context()
    ctx.push()
    db.create_all()
    cache.clear()
    try:
        yield application
    finally:
        db.session.remove()
        db.drop_all()
        cache.clear()
        db.engine.dispose()
        ctx.pop()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()


@pytest.fixture
def register_user(client):
    def _register(username="testuser", email="test@example.com", password="secret123"):
        return client.post(
            "/api/auth/register",
            json={"username": username, "email": email, "password": password},
        )

    return _register


@pytest.fixture
def auth_token(client, register_user):
    register_user()
    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "secret123"},
    )
    return response.get_json()["access_token"]


@pytest.fixture
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def refresh_token(client, register_user):
    register_user()
    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "secret123"},
    )
    return response.get_json()["refresh_token"]


@pytest.fixture
def user(app, register_user, client):
    register_user()
    with app.app_context():
        return User.query.filter_by(email="test@example.com").first()


@pytest.fixture
def second_user(app, client):
    client.post(
        "/api/auth/register",
        json={
            "username": "otheruser",
            "email": "other@example.com",
            "password": "secret123",
        },
    )
    with app.app_context():
        return User.query.filter_by(email="other@example.com").first()


@pytest.fixture
def second_auth_headers(client, second_user):
    response = client.post(
        "/api/auth/login",
        json={"email": "other@example.com", "password": "secret123"},
    )
    token = response.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def category(client, auth_headers):
    response = client.post(
        "/api/categories",
        json={"name": "Technology", "description": "Tech posts"},
        headers=auth_headers,
    )
    return response.get_json()


@pytest.fixture
def published_post(client, auth_headers, category):
    response = client.post(
        "/api/posts",
        json={
            "title": "Published Post",
            "content": "Hello world published content",
            "excerpt": "A short excerpt",
            "status": "published",
            "category_id": category["id"],
        },
        headers=auth_headers,
    )
    return response.get_json()


@pytest.fixture
def draft_post(client, auth_headers):
    response = client.post(
        "/api/posts",
        json={
            "title": "Draft Post",
            "content": "Draft content here",
            "status": "draft",
        },
        headers=auth_headers,
    )
    return response.get_json()


@pytest.fixture
def comment(client, auth_headers, published_post):
    response = client.post(
        f"/api/posts/{published_post['id']}/comments",
        json={"content": "Great article!"},
        headers=auth_headers,
    )
    return response.get_json()


def create_app(config_name="testing"):
    from app import create_app as factory

    return factory(config_name)
