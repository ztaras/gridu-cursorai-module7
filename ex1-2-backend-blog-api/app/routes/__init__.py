from app.routes.auth import auth_bp
from app.routes.categories import categories_bp
from app.routes.comments import comments_bp
from app.routes.posts import posts_bp
from app.routes.search import search_bp

__all__ = ["auth_bp", "categories_bp", "comments_bp", "posts_bp", "search_bp"]
