from app.cache_service import (
    POSTS_VERSION_KEY,
    categories_list_key,
    get_cached,
    invalidate_categories,
    invalidate_posts,
    invalidate_search,
    post_detail_key,
    posts_list_key,
    search_key,
    set_cached,
)


def test_posts_list_key_changes_on_invalidate(app):
    with app.app_context():
        key_before = posts_list_key(1, 10, "published", None, None)
        invalidate_posts()
        key_after = posts_list_key(1, 10, "published", None, None)
        assert key_before != key_after


def test_set_and_get_cached(app):
    with app.app_context():
        set_cached("test:key", {"value": 1})
        assert get_cached("test:key") == {"value": 1}


def test_invalidate_categories_bumps_version(app):
    with app.app_context():
        from app.extensions import cache

        cache.set("cache:categories:version", 1, timeout=0)
        key_before = categories_list_key()
        invalidate_categories()
        key_after = categories_list_key()
        assert key_before != key_after


def test_invalidate_search_bumps_version(app):
    with app.app_context():
        key_before = search_key("q", None, None, "published", 1, 10)
        invalidate_search()
        key_after = search_key("q", None, None, "published", 1, 10)
        assert key_before != key_after


def test_post_detail_key(app):
    with app.app_context():
        key = post_detail_key(42)
        assert "42" in key


def test_get_cached_missing(app):
    with app.app_context():
        assert get_cached("missing:key:xyz") is None


def test_bump_version_fallback(app, monkeypatch):
    with app.app_context():
        from app import cache_service
        from app.extensions import cache

        def fail_inc(_key):
            raise RuntimeError("inc not supported")

        monkeypatch.setattr(cache.cache, "inc", fail_inc, raising=False)
        cache.set(cache_service.POSTS_VERSION_KEY, 5, timeout=0)
        cache_service._bump_version(cache_service.POSTS_VERSION_KEY)
        assert cache.get(cache_service.POSTS_VERSION_KEY) == 6
