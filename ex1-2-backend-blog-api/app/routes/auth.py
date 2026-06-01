from flask.views import MethodView
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required
from flask_smorest import Blueprint

from app.auth_utils import get_current_user
from app.errors import APIError
from app.extensions import db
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
    @auth_bp.arguments(UserRegisterSchema)
    @auth_bp.response(201, UserSchema)
    def post(self, data):
        if User.query.filter_by(email=data["email"]).first():
            raise APIError("Email already registered", status_code=409)
        if User.query.filter_by(username=data["username"]).first():
            raise APIError("Username already taken", status_code=409)

        user = User(username=data["username"], email=data["email"])
        user.set_password(data["password"])
        db.session.add(user)
        db.session.commit()
        return user


@auth_bp.route("/login")
class LoginView(MethodView):
    @auth_bp.arguments(UserLoginSchema)
    @auth_bp.response(200, TokenResponseSchema)
    def post(self, data):
        user = User.query.filter_by(email=data["email"]).first()
        if not user or not user.check_password(data["password"]):
            raise APIError("Invalid email or password", status_code=401)
        if not user.is_active:
            raise APIError("Account is inactive", status_code=403)

        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
        }


@auth_bp.route("/refresh")
class RefreshView(MethodView):
    @jwt_required(refresh=True)
    @auth_bp.response(200, TokenResponseSchema)
    def post(self):
        user_id = get_jwt_identity()
        user = db.session.get(User, int(user_id))
        if not user or not user.is_active:
            raise APIError("Invalid or inactive user", status_code=401)
        access_token = create_access_token(identity=str(user.id))
        return {
            "access_token": access_token,
            "refresh_token": None,
            "token_type": "Bearer",
        }


@auth_bp.route("/me")
class MeView(MethodView):
    @jwt_required()
    @auth_bp.response(200, UserSchema)
    def get(self):
        return get_current_user()
