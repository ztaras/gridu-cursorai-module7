from functools import wraps

from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.errors import APIError
from app.extensions import db
from app.models import User


def get_current_user():
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if not user:
        raise APIError("Authentication required", status_code=401, code="UNAUTHORIZED")
    return user


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user = get_current_user()
            if user.role not in roles:
                raise APIError(
                    "Insufficient permissions",
                    status_code=403,
                    code="FORBIDDEN",
                )
            return f(*args, **kwargs)

        return decorated

    return decorator


def admin_required(f):
    return role_required("admin")(f)


def agent_or_admin_required(f):
    return role_required("agent", "admin")(f)
