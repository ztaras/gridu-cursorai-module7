import io

import pytest

from app.services.email_service import get_sent_emails


class TestTicketCreation:
    def test_create_ticket_success(self, client, customer_headers, sample_ticket_data):
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["ticket_number"].startswith("TICK-")
        assert data["status"] == "open"
        assert data["priority"] == "high"
        assert data["category"] == "technical"

    def test_ticket_number_format(self, client, customer_headers, sample_ticket_data):
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        ticket_number = resp.get_json()["ticket_number"]
        parts = ticket_number.split("-")
        assert len(parts) == 3
        assert parts[0] == "TICK"
        assert len(parts[1]) == 8
        assert len(parts[2]) == 4

    def test_email_confirmation_sent(self, client, customer_headers, sample_ticket_data):
        client.post("/api/tickets", json=sample_ticket_data, headers=customer_headers)
        emails = get_sent_emails()
        assert len(emails) == 1
        assert emails[0]["to"] == "test@example.com"
        assert "TICK-" in emails[0]["subject"]

    def test_create_requires_auth(self, client, sample_ticket_data):
        resp = client.post("/api/tickets", json=sample_ticket_data)
        assert resp.status_code == 401

    def test_subject_too_short(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["subject"] = "Hi"
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 400
        assert "subject" in resp.get_json()["errors"]

    def test_subject_too_long(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["subject"] = "A" * 201
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 400

    def test_description_too_short(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["description"] = "Too short"
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 400

    def test_invalid_priority(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["priority"] = "critical"
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 400

    def test_invalid_category(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["category"] = "unknown"
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 400

    def test_invalid_email(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["customer_email"] = "bad-email"
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 400

    def test_xss_sanitized(self, client, customer_headers, sample_ticket_data):
        sample_ticket_data["description"] = (
            "<script>alert('xss')</script>This is a long enough description."
        )
        resp = client.post(
            "/api/tickets", json=sample_ticket_data, headers=customer_headers
        )
        assert resp.status_code == 201
        assert "<script>" not in resp.get_json()["description"]

    def test_create_with_attachments(self, client, customer_headers, sample_ticket_data):
        data = {**sample_ticket_data}
        pdf_data = io.BytesIO(b"%PDF-1.4 fake pdf content here for testing")
        resp = client.post(
            "/api/tickets",
            data={
                **data,
                "attachments": (pdf_data, "report.pdf"),
            },
            headers=customer_headers,
            content_type="multipart/form-data",
        )
        assert resp.status_code == 201
        assert len(resp.get_json()["attachments"]) == 1

    def test_reject_invalid_attachment_type(
        self, client, customer_headers, sample_ticket_data
    ):
        exe_data = io.BytesIO(b"fake exe content")
        resp = client.post(
            "/api/tickets",
            data={
                **sample_ticket_data,
                "attachments": (exe_data, "malware.exe"),
            },
            headers=customer_headers,
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400


class TestTicketAccess:
    def test_customer_sees_own_tickets(
        self, client, customer_headers, created_ticket
    ):
        resp = client.get("/api/tickets", headers=customer_headers)
        assert resp.status_code == 200
        assert len(resp.get_json()["items"]) == 1

    def test_customer_cannot_see_others_tickets(
        self, client, created_ticket, app
    ):
        from tests.conftest import register_user, login, auth_headers

        register_user(client, name="Other", email="other@example.com")
        token = login(client, email="other@example.com").get_json()["access_token"]
        resp = client.get("/api/tickets", headers=auth_headers(token))
        assert resp.status_code == 200
        assert len(resp.get_json()["items"]) == 0

    def test_get_ticket_detail(self, client, customer_headers, created_ticket):
        resp = client.get(
            f"/api/tickets/{created_ticket['id']}", headers=customer_headers
        )
        assert resp.status_code == 200
        assert resp.get_json()["ticket_number"] == created_ticket["ticket_number"]

    def test_admin_sees_all_tickets(
        self, client, admin_headers, created_ticket
    ):
        resp = client.get("/api/tickets", headers=admin_headers)
        assert resp.status_code == 200
        assert len(resp.get_json()["items"]) == 1
