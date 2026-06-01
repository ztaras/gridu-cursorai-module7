from app.errors import APIError, error_response


class TestErrors:
    def test_api_error_format(self, app):
        with app.app_context():
            with app.test_request_context():
                response, status = error_response(
                    "Test error", "VALIDATION_ERROR", 400, {"field": ["error"]}
                )
                data = response.get_json()
                assert status == 400
                assert data["status"] == "error"
                assert data["code"] == "VALIDATION_ERROR"
                assert data["errors"]["field"] == ["error"]

    def test_not_found(self, client, customer_headers):
        resp = client.get("/api/tickets/99999", headers=customer_headers)
        assert resp.status_code == 404
        assert resp.get_json()["code"] == "NOT_FOUND"

    def test_health_check(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "ok"

    def test_admin_delete_ticket(
        self, client, admin_headers, created_ticket
    ):
        resp = client.delete(
            f"/api/tickets/{created_ticket['id']}", headers=admin_headers
        )
        assert resp.status_code == 200

    def test_non_admin_cannot_delete(
        self, client, customer_headers, created_ticket
    ):
        resp = client.delete(
            f"/api/tickets/{created_ticket['id']}", headers=customer_headers
        )
        assert resp.status_code == 403
