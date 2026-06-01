def test_list_posts(client, published_post, draft_post):
    response = client.get("/api/posts")
    assert response.status_code == 200
    data = response.get_json()
    assert data["pagination"]["total"] == 1
    assert data["items"][0]["title"] == "Published Post"


def test_list_posts_pagination(client, auth_headers):
    for index in range(3):
        client.post(
            "/api/posts",
            json={
                "title": f"Post {index}",
                "content": f"Content {index}",
                "status": "published",
            },
            headers=auth_headers,
        )

    response = client.get("/api/posts?per_page=2&page=2")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data["items"]) == 1
    assert data["pagination"]["pages"] == 2


def test_list_posts_filter_by_category(client, auth_headers, category, published_post):
    response = client.get(f"/api/posts?category_id={category['id']}")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 1


def test_list_posts_filter_by_author(client, auth_headers, published_post, user):
    response = client.get(f"/api/posts?author_id={user.id}")
    assert response.status_code == 200
    assert response.get_json()["pagination"]["total"] == 1


def test_create_post(client, auth_headers, category):
    response = client.post(
        "/api/posts",
        json={
            "title": "New Post",
            "content": "Content body",
            "status": "published",
            "category_id": category["id"],
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.get_json()["slug"] == "new-post"


def test_create_post_requires_auth(client):
    response = client.post(
        "/api/posts",
        json={"title": "No Auth", "content": "Body"},
    )
    assert response.status_code == 401


def test_create_post_invalid_category(client, auth_headers):
    response = client.post(
        "/api/posts",
        json={"title": "Bad Cat", "content": "Body", "category_id": 9999},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_get_published_post(client, published_post):
    response = client.get(f"/api/posts/{published_post['id']}")
    assert response.status_code == 200
    assert response.get_json()["title"] == "Published Post"


def test_get_draft_post_hidden(client, draft_post):
    response = client.get(f"/api/posts/{draft_post['id']}")
    assert response.status_code == 404


def test_get_draft_post_as_author(client, draft_post, auth_headers):
    response = client.get(f"/api/posts/{draft_post['id']}", headers=auth_headers)
    assert response.status_code == 200


def test_get_post_not_found(client):
    response = client.get("/api/posts/9999")
    assert response.status_code == 404


def test_update_post(client, published_post, auth_headers):
    response = client.put(
        f"/api/posts/{published_post['id']}",
        json={"title": "Updated Title", "content": "Updated content"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.get_json()["title"] == "Updated Title"
    assert response.get_json()["slug"] == "updated-title"


def test_update_post_forbidden(client, published_post, second_auth_headers):
    response = client.put(
        f"/api/posts/{published_post['id']}",
        json={"title": "Hacked"},
        headers=second_auth_headers,
    )
    assert response.status_code == 403


def test_delete_post(client, published_post, auth_headers):
    response = client.delete(
        f"/api/posts/{published_post['id']}",
        headers=auth_headers,
    )
    assert response.status_code == 204
    assert client.get(f"/api/posts/{published_post['id']}").status_code == 404


def test_delete_post_forbidden(client, published_post, second_auth_headers):
    response = client.delete(
        f"/api/posts/{published_post['id']}",
        headers=second_auth_headers,
    )
    assert response.status_code == 403


def test_posts_list_uses_cache(client, published_post, app):
    from app.cache_service import posts_list_key
    from app.extensions import cache

    client.get("/api/posts")
    cache_key = posts_list_key(1, 10, "published", None, None)
    assert cache.get(cache_key) is not None


def test_post_create_invalidates_cache(client, auth_headers, published_post, app):
    from app.cache_service import posts_list_key
    from app.extensions import cache

    client.get("/api/posts")
    old_key = posts_list_key(1, 10, "published", None, None)
    assert cache.get(old_key) is not None

    client.post(
        "/api/posts",
        json={"title": "Another", "content": "More content", "status": "published"},
        headers=auth_headers,
    )
    new_key = posts_list_key(1, 10, "published", None, None)
    assert new_key != old_key

    response = client.get("/api/posts")
    assert response.get_json()["pagination"]["total"] == 2
    assert cache.get(new_key) is not None
