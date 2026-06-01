import os

from dotenv import load_dotenv
from flask import Flask, jsonify

load_dotenv()

from app.config import config_by_name
from app.errors import register_error_handlers
from app.extensions import api, db, jwt, limiter, migrate
from app.routes import auth_bp, tickets_bp


def create_app(config_name=None):
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    api.init_app(app)

    register_error_handlers(app)
    register_jwt_handlers(jwt)

    api.register_blueprint(auth_bp)
    api.register_blueprint(tickets_bp)

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    with app.app_context():
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        if not app.config.get("TESTING"):
            db.create_all()

    return app


def register_jwt_handlers(jwt_manager):
    @jwt_manager.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Token has expired",
                    "code": "UNAUTHORIZED",
                }
            ),
            401,
        )

    @jwt_manager.invalid_token_loader
    def invalid_token_callback(error):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Invalid token",
                    "code": "UNAUTHORIZED",
                }
            ),
            401,
        )

    @jwt_manager.unauthorized_loader
    def missing_token_callback(error):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Authentication required",
                    "code": "UNAUTHORIZED",
                }
            ),
            401,
        )
