def test_swagger_ui(client):
    response = client.get("/swagger-ui")
    assert response.status_code == 200


def test_openapi_json(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.get_json()
    assert data["info"]["title"] == "Blog Platform API"
