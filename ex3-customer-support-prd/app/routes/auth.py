from flask.views import MethodView
from flask_jwt_extended import create_access_token, jwt_required
from flask_smorest import Blueprint

from app.auth_utils import get_current_user
from app.errors import APIError
from app.extensions import db, limiter
from app.models import User
from app.schemas import (
    TokenResponseSchema,
    UserLoginSchema,
    UserRegisterSchema,
    UserSchema,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth", description="Authentication")


@auth_bp.route("/register")
class RegisterView(MethodView):
    @limiter.limit("100 per minute")
    @auth_bp.arguments(UserRegisterSchema)
    @auth_bp.response(201, UserSchema)
    def post(self, data):
        if User.query.filter_by(email=data["email"]).first():
            raise APIError(
                "Email already registered",
                status_code=409,
                code="CONFLICT",
            )

        user = User(
            name=data["name"],
            email=data["email"],
            role=data.get("role", "customer"),
        )
        user.set_password(data["password"])
        db.session.add(user)
        db.session.commit()
        return user


@auth_bp.route("/login")
class LoginView(MethodView):
    @limiter.limit("100 per minute")
    @auth_bp.arguments(UserLoginSchema)
    @auth_bp.response(200, TokenResponseSchema)
    def post(self, data):
        user = User.query.filter_by(email=data["email"]).first()
        if not user or not user.check_password(data["password"]):
            raise APIError(
                "Invalid email or password",
                status_code=401,
                code="UNAUTHORIZED",
            )

        access_token = create_access_token(identity=str(user.id))
        return {"access_token": access_token, "token_type": "Bearer"}


@auth_bp.route("/logout")
class LogoutView(MethodView):
    @jwt_required()
    @auth_bp.response(200, description="Logged out successfully")
    def post(self):
        return {"message": "Logged out successfully"}


@auth_bp.route("/me")
class MeView(MethodView):
    @jwt_required()
    @auth_bp.response(200, UserSchema)
    def get(self):
        return get_current_user()
