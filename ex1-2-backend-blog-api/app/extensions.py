from apispec.ext.marshmallow import MarshmallowPlugin
from flask_caching import Cache
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_smorest import Api
from flask_sqlalchemy import SQLAlchemy

from app.openapi import schema_name_resolver

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
api = Api(
    spec_kwargs={
        "marshmallow_plugin": MarshmallowPlugin(
            schema_name_resolver=schema_name_resolver
        ),
    }
)
cache = Cache()
