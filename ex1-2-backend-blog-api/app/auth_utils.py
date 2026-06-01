from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.errors import APIError
from app.extensions import db
from app.models import User


def get_current_user():
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    if not user or not user.is_active:
        raise APIError("Invalid or inactive user", status_code=401)
    return user


def jwt_required_active(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        get_current_user()
        return f(*args, **kwargs)

    return decorated
