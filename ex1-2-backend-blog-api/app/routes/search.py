from flask import request
from flask.views import MethodView
from flask_smorest import Blueprint
from marshmallow import ValidationError
from sqlalchemy import or_

from app.errors import APIError
from app.models import Category, Post, User
from app.schemas import PostListSchema, SearchQuerySchema

search_bp = Blueprint("search", __name__, url_prefix="/api/search", description="Search")


@search_bp.route("")
class SearchView(MethodView):
    @search_bp.response(200, PostListSchema)
    def get(self):
        try:
            params = SearchQuerySchema().load(request.args)
        except ValidationError as exc:
            raise APIError("Invalid search parameters", status_code=422, errors=exc.messages)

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
                return {
                    "items": [],
                    "pagination": {"page": 1, "per_page": params["per_page"], "total": 0, "pages": 0},
                }
            query = query.filter(Post.category_id == category.id)

        if params.get("author"):
            author = User.query.filter(
                or_(User.username.ilike(params["author"]), User.email.ilike(params["author"]))
            ).first()
            if not author:
                return {
                    "items": [],
                    "pagination": {"page": 1, "per_page": params["per_page"], "total": 0, "pages": 0},
                }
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
