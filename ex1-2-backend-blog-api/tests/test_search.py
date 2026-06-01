def test_search_by_query(client, published_post):
    response = client.get("/api/search?q=hello")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 1


def test_search_by_category(client, published_post, category):
    response = client.get(f"/api/search?category={category['slug']}")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 1


def test_search_by_category_name(client, published_post, category):
    response = client.get("/api/search?category=Technology")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 1


def test_search_by_author(client, published_post, user):
    response = client.get(f"/api/search?author={user.username}")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 1


def test_search_no_results(client, published_post):
    response = client.get("/api/search?q=nonexistent-term-xyz")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 0


def test_search_unknown_category(client, published_post):
    response = client.get("/api/search?category=unknown-category")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 0


def test_search_unknown_author(client, published_post):
    response = client.get("/api/search?author=unknownuser")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 0


def test_search_invalid_params(client):
    response = client.get("/api/search?per_page=200")
    assert response.status_code == 422


def test_search_uses_cache(client, published_post, app):
    from app.cache_service import search_key
    from app.extensions import cache

    client.get("/api/search?q=hello")
    key = search_key("hello", None, None, "published", 1, 10)
    assert cache.get(key) is not None


def test_search_invalidates_on_post_create(client, auth_headers, published_post, app):
    from app.cache_service import search_key
    from app.extensions import cache

    client.get("/api/search?q=hello")
    old_key = search_key("hello", None, None, "published", 1, 10)
    assert cache.get(old_key) is not None

    client.post(
        "/api/posts",
        json={"title": "Fresh", "content": "hello again", "status": "published"},
        headers=auth_headers,
    )
    new_key = search_key("hello", None, None, "published", 1, 10)
    assert new_key != old_key

    response = client.get("/api/search?q=hello")
    assert response.get_json()["pagination"]["total"] == 2
    assert cache.get(new_key) is not None
