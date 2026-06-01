from flask import request
from flask.views import MethodView
from flask_smorest import Blueprint
from marshmallow import ValidationError
from sqlalchemy import or_

from app.cache_service import get_cached, search_key, set_cached
from app.errors import APIError
from app.models import Category, Post, User
from app.schemas import PostListSchema, SearchQuerySchema

search_bp = Blueprint("search", __name__, url_prefix="/api/search", description="Search")


def _empty_search_result(per_page):
    return {
        "items": [],
        "pagination": {"page": 1, "per_page": per_page, "total": 0, "pages": 0},
    }


def _execute_search(params):
    query = Post.query

    if params.get("q"):
        term = f"%{params['q']}%"
        query = query.filter(
            or_(Post.title.ilike(term), Post.content.ilike(term), Post.excerpt.ilike(term))
        )

    if params.get("category"):
        category = Category.query.filter(
            or_(Category.slug == params["category"], Category.name.ilike(params["category"]))
        ).first()
        if not category:
            return _empty_search_result(params["per_page"])
        query = query.filter(Post.category_id == category.id)

    if params.get("author"):
        author = User.query.filter(
            or_(User.username.ilike(params["author"]), User.email.ilike(params["author"]))
        ).first()
        if not author:
            return _empty_search_result(params["per_page"])
        query = query.filter(Post.author_id == author.id)

    status = params.get("status", "published")
    if status:
        query = query.filter(Post.status == status)

    pagination = query.order_by(Post.created_at.desc()).paginate(
        page=params["page"], per_page=params["per_page"], error_out=False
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


@search_bp.route("")
class SearchView(MethodView):
    @search_bp.response(200, PostListSchema)
    def get(self):
        try:
            params = SearchQuerySchema().load(request.args)
        except ValidationError as exc:
            raise APIError("Invalid search parameters", status_code=422, errors=exc.messages)

        cache_key = search_key(
            params.get("q"),
            params.get("category"),
            params.get("author"),
            params.get("status", "published"),
            params["page"],
            params["per_page"],
        )
        cached = get_cached(cache_key)
        if cached is not None:
            return cached

        result = _execute_search(params)
        set_cached(cache_key, PostListSchema().dump(result))
        return result
