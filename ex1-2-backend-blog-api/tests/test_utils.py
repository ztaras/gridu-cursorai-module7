from app.models import Post, User
from app.utils import make_unique_slug, slugify


def test_slugify_basic():
    assert slugify("Hello World!") == "hello-world"


def test_slugify_special_chars():
    assert slugify("Café & Résumé") == "cafe-resume"


def test_slugify_empty_fallback():
    assert slugify("!!!") == "item"


def test_make_unique_slug(app):
    with app.app_context():
        from app.extensions import db

        user = User(username="author", email="a@example.com", password_hash="x")
        db.session.add(user)
        db.session.commit()

        post = Post(
            title="Test",
            slug="hello-world",
            content="body",
            author_id=user.id,
        )
        db.session.add(post)
        db.session.commit()

        slug = make_unique_slug(Post, "hello-world")
        assert slug == "hello-world-1"


def test_make_unique_slug_exclude_id(app):
    with app.app_context():
        from app.extensions import db

        user = User(username="author2", email="b@example.com", password_hash="x")
        db.session.add(user)
        db.session.commit()

        post = Post(
            title="Test",
            slug="unique-slug",
            content="body",
            author_id=user.id,
        )
        db.session.add(post)
        db.session.commit()

        slug = make_unique_slug(Post, "unique-slug", exclude_id=post.id)
        assert slug == "unique-slug"
