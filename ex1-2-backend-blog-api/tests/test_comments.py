def test_list_comments(client, published_post, comment):
    response = client.get(f"/api/posts/{published_post['id']}/comments")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 1
    assert data[0]["content"] == "Great article!"


def test_create_comment(client, published_post, auth_headers):
    response = client.post(
        f"/api/posts/{published_post['id']}/comments",
        json={"content": "Nice read"},
        headers=auth_headers,
    )
    assert response.status_code == 201


def test_create_nested_comment(client, published_post, comment, auth_headers):
    response = client.post(
        f"/api/posts/{published_post['id']}/comments",
        json={"content": "Reply here", "parent_id": comment["id"]},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.get_json()["parent_id"] == comment["id"]


def test_create_comment_invalid_parent(client, published_post, auth_headers):
    response = client.post(
        f"/api/posts/{published_post['id']}/comments",
        json={"content": "Bad parent", "parent_id": 9999},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_create_comment_post_not_found(client, auth_headers):
    response = client.post(
        "/api/posts/9999/comments",
        json={"content": "Orphan"},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_get_comment(client, comment):
    response = client.get(f"/api/comments/{comment['id']}")
    assert response.status_code == 200


def test_get_comment_not_found(client):
    response = client.get("/api/comments/9999")
    assert response.status_code == 404


def test_update_comment(client, comment, auth_headers):
    response = client.put(
        f"/api/comments/{comment['id']}",
        json={"content": "Edited comment"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.get_json()["content"] == "Edited comment"


def test_update_comment_forbidden(client, comment, second_auth_headers):
    response = client.put(
        f"/api/comments/{comment['id']}",
        json={"content": "Hacked"},
        headers=second_auth_headers,
    )
    assert response.status_code == 403


def test_delete_comment(client, comment, auth_headers):
    response = client.delete(
        f"/api/comments/{comment['id']}",
        headers=auth_headers,
    )
    assert response.status_code == 204


def test_delete_comment_forbidden(client, comment, second_auth_headers):
    response = client.delete(
        f"/api/comments/{comment['id']}",
        headers=second_auth_headers,
    )
    assert response.status_code == 403
