from flask import jsonify
from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    status_code = 400
    code = "VALIDATION_ERROR"

    def __init__(self, message, status_code=None, code=None, errors=None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code
        self.errors = errors or {}


def error_response(message, code, status_code, errors=None):
    payload = {"status": "error", "message": message, "code": code}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status_code


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(error):
        return error_response(
            error.message, error.code, error.status_code, error.errors or None
        )

    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        return error_response(
            "Input validation failed",
            "VALIDATION_ERROR",
            400,
            error.messages,
        )

    @app.errorhandler(404)
    def handle_not_found(error):
        return error_response("Resource not found", "NOT_FOUND", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        return error_response("Method not allowed", "VALIDATION_ERROR", 405)

    @app.errorhandler(429)
    def handle_rate_limit(error):
        return error_response(
            "Too many requests. Please try again later.",
            "RATE_LIMIT_EXCEEDED",
            429,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        code_map = {
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            409: "CONFLICT",
        }
        return error_response(
            error.description,
            code_map.get(error.code, "VALIDATION_ERROR"),
            error.code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if app.debug:
            raise error
        return error_response(
            "An unexpected error occurred", "INTERNAL_ERROR", 500
        )
