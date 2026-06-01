import io
import pytest

from app.extensions import db
from app.models import Ticket, User
from app.services.email_service import clear_sent_emails, get_sent_emails


@pytest.fixture
def app():
    application = create_app("testing")
    ctx = application.app_context()
    ctx.push()
    db.create_all()
    clear_sent_emails()
    try:
        yield application
    finally:
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        clear_sent_emails()
        ctx.pop()


@pytest.fixture
def client(app):
    return app.test_client()


def create_app(config_name="testing"):
    from app import create_app as factory

    return factory(config_name)


def register_user(client, name="Test User", email="test@example.com", password="secret123", role="customer"):
    return client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )


def login(client, email="test@example.com", password="secret123"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer_token(client):
    register_user(client)
    resp = login(client)
    return resp.get_json()["access_token"]


@pytest.fixture
def customer_headers(customer_token):
    return auth_headers(customer_token)


@pytest.fixture
def agent_user(app, client):
    register_user(client, name="Agent One", email="agent@example.com", role="agent")
    with app.app_context():
        user = User.query.filter_by(email="agent@example.com").first()
        user.expertise_areas = ["technical", "billing"]
        user.availability_status = "available"
        db.session.commit()
        agent_id = user.id
    with app.app_context():
        return db.session.get(User, agent_id)


@pytest.fixture
def agent_token(client, agent_user):
    resp = login(client, email="agent@example.com")
    return resp.get_json()["access_token"]


@pytest.fixture
def agent_headers(agent_token):
    return auth_headers(agent_token)


@pytest.fixture
def admin_user(app, client):
    register_user(client, name="Admin User", email="admin@example.com", role="admin")
    with app.app_context():
        return User.query.filter_by(email="admin@example.com").first()


@pytest.fixture
def admin_token(client, admin_user):
    resp = login(client, email="admin@example.com")
    return resp.get_json()["access_token"]


@pytest.fixture
def admin_headers(admin_token):
    return auth_headers(admin_token)


@pytest.fixture
def sample_ticket_data():
    return {
        "subject": "Cannot login to account",
        "description": "I am unable to login to my account since yesterday morning.",
        "priority": "high",
        "category": "technical",
        "customer_email": "test@example.com",
    }


@pytest.fixture
def created_ticket(client, customer_headers, sample_ticket_data):
    resp = client.post("/api/tickets", json=sample_ticket_data, headers=customer_headers)
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()


def create_agent(client, email, expertise=None):
    register_user(client, name=f"Agent {email}", email=email, role="agent")
    resp = login(client, email=email)
    return resp.get_json()["access_token"]
