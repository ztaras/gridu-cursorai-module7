from flask.views import MethodView
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint

from app.auth_utils import get_current_user
from app.cache_service import (
    categories_list_key,
    category_detail_key,
    get_cached,
    invalidate_categories,
    set_cached,
)
from app.errors import APIError
from app.extensions import db
from app.models import Category
from app.schemas import CategoryCreateSchema, CategorySchema, CategoryUpdateSchema
from app.utils import make_unique_slug, slugify

categories_bp = Blueprint(
    "categories", __name__, url_prefix="/api/categories", description="Category management"
)


@categories_bp.route("")
class CategoryListView(MethodView):
    @categories_bp.response(200, CategorySchema(many=True))
    def get(self):
        cache_key = categories_list_key()
        cached = get_cached(cache_key)
        if cached is not None:
            return cached

        categories = Category.query.order_by(Category.name).all()
        set_cached(cache_key, CategorySchema(many=True).dump(categories))
        return categories

    @jwt_required()
    @categories_bp.arguments(CategoryCreateSchema)
    @categories_bp.response(201, CategorySchema)
    def post(self, data):
        if Category.query.filter_by(name=data["name"]).first():
            raise APIError("Category name already exists", status_code=409)

        slug = make_unique_slug(Category, slugify(data["name"]))
        category = Category(
            name=data["name"],
            slug=slug,
            description=data.get("description"),
        )
        db.session.add(category)
        db.session.commit()
        invalidate_categories()
        return category


@categories_bp.route("/<int:category_id>")
class CategoryDetailView(MethodView):
    @categories_bp.response(200, CategorySchema)
    def get(self, category_id):
        cache_key = category_detail_key(category_id)
        cached = get_cached(cache_key)
        if cached is not None:
            return cached

        category = db.session.get(Category, category_id)
        if not category:
            raise APIError("Category not found", status_code=404)

        set_cached(cache_key, CategorySchema().dump(category))
        return category

    @jwt_required()
    @categories_bp.arguments(CategoryUpdateSchema)
    @categories_bp.response(200, CategorySchema)
    def put(self, data, category_id):
        category = db.session.get(Category, category_id)
        if not category:
            raise APIError("Category not found", status_code=404)

        if "name" in data and data["name"] != category.name:
            if Category.query.filter_by(name=data["name"]).first():
                raise APIError("Category name already exists", status_code=409)
            category.name = data["name"]
            category.slug = make_unique_slug(
                Category, slugify(data["name"]), exclude_id=category.id
            )

        if "description" in data:
            category.description = data["description"]

        db.session.commit()
        invalidate_categories()
        return category

    @jwt_required()
    @categories_bp.response(204)
    def delete(self, category_id):
        category = db.session.get(Category, category_id)
        if not category:
            raise APIError("Category not found", status_code=404)
        if category.posts.count() > 0:
            raise APIError(
                "Cannot delete category with associated posts", status_code=409
            )
        db.session.delete(category)
        db.session.commit()
        invalidate_categories()
        return ""
