import pytest

from app.extensions import db
from app.models import Ticket
from app.services.email_service import clear_sent_emails, get_sent_emails


class TestAssignment:
    def test_admin_manual_assign(
        self, client, admin_headers, agent_user, created_ticket
    ):
        clear_sent_emails()
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "assigned"
        assert data["assigned_to_id"] == agent_user.id

        emails = get_sent_emails()
        assert any(e["to"] == "agent@example.com" for e in emails)

    def test_assignment_history(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )
        resp = client.get(
            f"/api/tickets/{created_ticket['id']}/history",
            headers=agent_headers,
        )
        assert resp.status_code == 200
        history = resp.get_json()
        assignments = [h for h in history if h.get("type") == "assignment"]
        assert len(assignments) == 1

    def test_auto_assign(
        self, client, admin_headers, agent_user, created_ticket
    ):
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"auto_assign": True},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["assigned_to_id"] == agent_user.id

    def test_reassign(
        self, client, admin_headers, agent_user, created_ticket, app
    ):
        from tests.conftest import register_user

        register_user(
            client, name="Agent Two", email="agent2@example.com", role="agent"
        )
        with app.app_context():
            agent2 = db.session.query(
                __import__("app.models", fromlist=["User"]).User
            ).filter_by(email="agent2@example.com").first()

        client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent2.id},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["assigned_to_id"] == agent2.id

        history = client.get(
            f"/api/tickets/{created_ticket['id']}/history",
            headers=admin_headers,
        ).get_json()
        assignments = [h for h in history if h.get("type") == "assignment"]
        assert len(assignments) == 2

    def test_non_admin_cannot_assign(
        self, client, customer_headers, agent_user, created_ticket
    ):
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=customer_headers,
        )
        assert resp.status_code == 403


class TestStatusManagement:
    def _assign_ticket(self, client, admin_headers, agent_user, ticket_id):
        client.post(
            f"/api/tickets/{ticket_id}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )

    def test_valid_transition_open_to_closed(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        self._assign_ticket(
            client, admin_headers, agent_user, created_ticket["id"]
        )
        resp = client.put(
            f"/api/tickets/{created_ticket['id']}/status",
            json={"status": "closed"},
            headers=agent_headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "closed"

    def test_valid_transition_assigned_to_in_progress(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        self._assign_ticket(
            client, admin_headers, agent_user, created_ticket["id"]
        )
        resp = client.put(
            f"/api/tickets/{created_ticket['id']}/status",
            json={"status": "in_progress"},
            headers=agent_headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "in_progress"

    def test_invalid_transition(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        self._assign_ticket(
            client, admin_headers, agent_user, created_ticket["id"]
        )
        resp = client.put(
            f"/api/tickets/{created_ticket['id']}/status",
            json={"status": "resolved"},
            headers=agent_headers,
        )
        assert resp.status_code == 400

    def test_status_change_logged(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        self._assign_ticket(
            client, admin_headers, agent_user, created_ticket["id"]
        )
        client.put(
            f"/api/tickets/{created_ticket['id']}/status",
            json={"status": "in_progress"},
            headers=agent_headers,
        )
        resp = client.get(
            f"/api/tickets/{created_ticket['id']}/history",
            headers=agent_headers,
        )
        status_changes = [
            h for h in resp.get_json() if h.get("new_status") == "in_progress"
        ]
        assert len(status_changes) >= 1

    def test_status_change_notification(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        clear_sent_emails()
        self._assign_ticket(
            client, admin_headers, agent_user, created_ticket["id"]
        )
        clear_sent_emails()
        client.put(
            f"/api/tickets/{created_ticket['id']}/status",
            json={"status": "in_progress"},
            headers=agent_headers,
        )
        emails = get_sent_emails()
        assert len(emails) >= 1
        assert any("Status Update" in e["subject"] for e in emails)

    def test_full_workflow(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        tid = created_ticket["id"]
        self._assign_ticket(client, admin_headers, agent_user, tid)

        for status in ["in_progress", "waiting", "in_progress", "resolved", "closed"]:
            resp = client.put(
                f"/api/tickets/{tid}/status",
                json={"status": status},
                headers=agent_headers,
            )
            assert resp.status_code == 200, f"Failed at status {status}"

    def test_customer_cannot_change_status(
        self, client, customer_headers, created_ticket
    ):
        resp = client.put(
            f"/api/tickets/{created_ticket['id']}/status",
            json={"status": "closed"},
            headers=customer_headers,
        )
        assert resp.status_code == 403


class TestComments:
    def test_customer_adds_comment(
        self, client, customer_headers, created_ticket
    ):
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "Any update on this issue?"},
            headers=customer_headers,
        )
        assert resp.status_code == 201
        assert resp.get_json()["content"] == "Any update on this issue?"

    def test_agent_adds_comment(
        self, client, admin_headers, agent_headers, agent_user, created_ticket
    ):
        client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "We are investigating your issue."},
            headers=agent_headers,
        )
        assert resp.status_code == 201

    def test_internal_comment_hidden_from_customer(
        self, client, admin_headers, agent_headers, customer_headers,
        agent_user, created_ticket
    ):
        client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )
        client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "Internal investigation notes.", "is_internal": True},
            headers=agent_headers,
        )
        client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "Public update for customer."},
            headers=agent_headers,
        )
        resp = client.get(
            f"/api/tickets/{created_ticket['id']}/comments",
            headers=customer_headers,
        )
        comments = resp.get_json()
        assert len(comments) == 1
        assert comments[0]["content"] == "Public update for customer."

    def test_customer_cannot_add_internal_comment(
        self, client, customer_headers, created_ticket
    ):
        resp = client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "Secret note", "is_internal": True},
            headers=customer_headers,
        )
        assert resp.status_code == 403

    def test_comments_chronological(
        self, client, customer_headers, created_ticket
    ):
        client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "First comment here"},
            headers=customer_headers,
        )
        client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "Second comment here"},
            headers=customer_headers,
        )
        resp = client.get(
            f"/api/tickets/{created_ticket['id']}/comments",
            headers=customer_headers,
        )
        comments = resp.get_json()
        assert len(comments) == 2
        assert comments[0]["content"] == "First comment here"
        assert comments[1]["content"] == "Second comment here"

    def test_comment_notification(
        self, client, admin_headers, agent_headers, customer_headers,
        agent_user, created_ticket
    ):
        clear_sent_emails()
        client.post(
            f"/api/tickets/{created_ticket['id']}/assign",
            json={"agent_id": agent_user.id},
            headers=admin_headers,
        )
        clear_sent_emails()
        client.post(
            f"/api/tickets/{created_ticket['id']}/comments",
            json={"content": "Please provide more details."},
            headers=agent_headers,
        )
        emails = get_sent_emails()
        assert any(e["to"] == "test@example.com" for e in emails)
