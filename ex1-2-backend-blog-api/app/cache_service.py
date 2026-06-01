"""Redis-backed caching helpers with version-based invalidation."""

from flask import current_app

from app.extensions import cache

POSTS_VERSION_KEY = "cache:posts:version"
CATEGORIES_VERSION_KEY = "cache:categories:version"
SEARCH_VERSION_KEY = "cache:search:version"


def _get_version(key: str) -> int:
    version = cache.get(key)
    if version is None:
        cache.set(key, 0, timeout=0)
        return 0
    return int(version)


def _bump_version(key: str) -> None:
    try:
        cache.inc(key)
    except Exception:
        cache.set(key, _get_version(key) + 1, timeout=0)


def posts_list_key(page, per_page, status, category_id, author_id) -> str:
    version = _get_version(POSTS_VERSION_KEY)
    return f"posts:list:v{version}:{page}:{per_page}:{status}:{category_id}:{author_id}"


def post_detail_key(post_id: int) -> str:
    version = _get_version(POSTS_VERSION_KEY)
    return f"posts:detail:v{version}:{post_id}"


def categories_list_key() -> str:
    version = _get_version(CATEGORIES_VERSION_KEY)
    return f"categories:list:v{version}"


def category_detail_key(category_id: int) -> str:
    version = _get_version(CATEGORIES_VERSION_KEY)
    return f"categories:detail:v{version}:{category_id}"


def search_key(q, category, author, status, page, per_page) -> str:
    version = _get_version(SEARCH_VERSION_KEY)
    return f"search:v{version}:{q}:{category}:{author}:{status}:{page}:{per_page}"


def get_cached(key: str):
    return cache.get(key)


def set_cached(key: str, value, timeout: int | None = None) -> None:
    if timeout is None:
        timeout = current_app.config.get("CACHE_DEFAULT_TIMEOUT", 300)
    cache.set(key, value, timeout=timeout)


def invalidate_posts() -> None:
    _bump_version(POSTS_VERSION_KEY)
    _bump_version(SEARCH_VERSION_KEY)


def invalidate_categories() -> None:
    _bump_version(CATEGORIES_VERSION_KEY)
    _bump_version(SEARCH_VERSION_KEY)


def invalidate_search() -> None:
    _bump_version(SEARCH_VERSION_KEY)


def clear_all_cache() -> None:
    cache.clear()
