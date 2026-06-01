from flask import request
from flask.views import MethodView
from flask_jwt_extended import get_jwt_identity, jwt_required, verify_jwt_in_request
from flask_smorest import Blueprint

from app.auth_utils import get_current_user
from app.cache_service import (
    get_cached,
    invalidate_posts,
    post_detail_key,
    posts_list_key,
    set_cached,
)
from app.errors import APIError
from app.extensions import db
from app.models import Category, Post
from app.schemas import PostCreateSchema, PostListSchema, PostSchema, PostUpdateSchema
from app.utils import make_unique_slug, slugify

posts_bp = Blueprint("posts", __name__, url_prefix="/api/posts", description="Blog posts")


def _get_post_or_404(post_id):
    post = db.session.get(Post, post_id)
    if not post:
        raise APIError("Post not found", status_code=404)
    return post


def _validate_category(category_id):
    if category_id is None:
        return
    category = db.session.get(Category, category_id)
    if not category:
        raise APIError("Category not found", status_code=404)


def _build_posts_list(page, per_page, status, category_id, author_id):
    query = Post.query
    if status:
        query = query.filter_by(status=status)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if author_id:
        query = query.filter_by(author_id=author_id)

    pagination = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "items": pagination.items,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        },
    }


@posts_bp.route("")
class PostListView(MethodView):
    @posts_bp.response(200, PostListSchema)
    def get(self):
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 10, type=int)
        status = request.args.get("status", "published")
        category_id = request.args.get("category_id", type=int)
        author_id = request.args.get("author_id", type=int)

        cache_key = posts_list_key(page, per_page, status, category_id, author_id)
        cached = get_cached(cache_key)
        if cached is not None:
            return cached

        result = _build_posts_list(page, per_page, status, category_id, author_id)
        set_cached(cache_key, PostListSchema().dump(result))
        return result

    @jwt_required()
    @posts_bp.arguments(PostCreateSchema)
    @posts_bp.response(201, PostSchema)
    def post(self, data):
        user = get_current_user()
        _validate_category(data.get("category_id"))

        slug = make_unique_slug(Post, slugify(data["title"]))
        post = Post(
            title=data["title"],
            slug=slug,
            content=data["content"],
            excerpt=data.get("excerpt"),
            status=data.get("status", "draft"),
            author_id=user.id,
            category_id=data.get("category_id"),
        )
        db.session.add(post)
        db.session.commit()
        invalidate_posts()
        return post


@posts_bp.route("/<int:post_id>")
class PostDetailView(MethodView):
    @posts_bp.response(200, PostSchema)
    def get(self, post_id):
        cache_key = post_detail_key(post_id)
        cached = get_cached(cache_key)
        if cached is not None:
            return cached

        post = _get_post_or_404(post_id)
        if post.status != "published":
            verify_jwt_in_request(optional=True)
            identity = get_jwt_identity()
            if not identity or int(identity) != post.author_id:
                raise APIError("Post not found", status_code=404)

        set_cached(cache_key, PostSchema().dump(post))
        return post

    @jwt_required()
    @posts_bp.arguments(PostUpdateSchema)
    @posts_bp.response(200, PostSchema)
    def put(self, data, post_id):
        user = get_current_user()
        post = _get_post_or_404(post_id)
        if post.author_id != user.id:
            raise APIError("Not authorized to update this post", status_code=403)

        if "title" in data:
            post.title = data["title"]
            post.slug = make_unique_slug(
                Post, slugify(data["title"]), exclude_id=post.id
            )
        if "content" in data:
            post.content = data["content"]
        if "excerpt" in data:
            post.excerpt = data["excerpt"]
        if "status" in data:
            post.status = data["status"]
        if "category_id" in data:
            _validate_category(data["category_id"])
            post.category_id = data["category_id"]

        db.session.commit()
        invalidate_posts()
        return post

    @jwt_required()
    @posts_bp.response(204)
    def delete(self, post_id):
        user = get_current_user()
        post = _get_post_or_404(post_id)
        if post.author_id != user.id:
            raise APIError("Not authorized to delete this post", status_code=403)
        db.session.delete(post)
        db.session.commit()
        invalidate_posts()
        return ""
