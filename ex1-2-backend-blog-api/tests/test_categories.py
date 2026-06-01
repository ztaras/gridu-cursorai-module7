def test_list_categories(client, category):
    response = client.get("/api/categories")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 1
    assert data[0]["name"] == "Technology"


def test_create_category(client, auth_headers):
    response = client.post(
        "/api/categories",
        json={"name": "Science", "description": "Science posts"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.get_json()["slug"] == "science"


def test_create_category_duplicate(client, auth_headers, category):
    response = client.post(
        "/api/categories",
        json={"name": "Technology"},
        headers=auth_headers,
    )
    assert response.status_code == 409


def test_create_category_requires_auth(client):
    response = client.post("/api/categories", json={"name": "Open"})
    assert response.status_code == 401


def test_get_category(client, category):
    response = client.get(f"/api/categories/{category['id']}")
    assert response.status_code == 200
    assert response.get_json()["name"] == "Technology"


def test_get_category_not_found(client):
    response = client.get("/api/categories/9999")
    assert response.status_code == 404


def test_update_category(client, category, auth_headers):
    response = client.put(
        f"/api/categories/{category['id']}",
        json={"name": "Tech Updated", "description": "Updated"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.get_json()["slug"] == "tech-updated"


def test_update_category_duplicate_name(client, auth_headers, category):
    client.post(
        "/api/categories",
        json={"name": "Science"},
        headers=auth_headers,
    )
    response = client.put(
        f"/api/categories/{category['id']}",
        json={"name": "Science"},
        headers=auth_headers,
    )
    assert response.status_code == 409


def test_delete_category(client, auth_headers):
    response = client.post(
        "/api/categories",
        json={"name": "Empty"},
        headers=auth_headers,
    )
    category_id = response.get_json()["id"]
    response = client.delete(f"/api/categories/{category_id}", headers=auth_headers)
    assert response.status_code == 204


def test_delete_category_with_posts(client, category, published_post, auth_headers):
    response = client.delete(
        f"/api/categories/{category['id']}",
        headers=auth_headers,
    )
    assert response.status_code == 409


def test_categories_list_uses_cache(client, category, app):
    from app.cache_service import categories_list_key
    from app.extensions import cache

    client.get("/api/categories")
    assert cache.get(categories_list_key()) is not None


def test_category_create_invalidates_cache(client, auth_headers, category, app):
    from app.cache_service import categories_list_key
    from app.extensions import cache

    client.get("/api/categories")
    old_key = categories_list_key()
    assert cache.get(old_key) is not None

    client.post("/api/categories", json={"name": "New Cat"}, headers=auth_headers)
    new_key = categories_list_key()
    assert new_key != old_key

    response = client.get("/api/categories")
    assert len(response.get_json()) == 2
    assert cache.get(new_key) is not None
