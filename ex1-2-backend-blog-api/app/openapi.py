"""OpenAPI / apispec helpers."""

from apispec.ext.marshmallow.common import resolve_schema_cls


def schema_name_resolver(schema) -> str:
    """Resolve unique OpenAPI component names from Marshmallow schemas."""
    schema_cls = resolve_schema_cls(schema)
    if isinstance(schema_cls, list):
        schema_cls = schema_cls[0]

    meta_name = getattr(getattr(schema_cls, "Meta", None), "schema_name", None)
    if meta_name:
        return meta_name

    name = schema_cls.__name__
    if name.endswith("Schema"):
        name = name[:-6] or name
    return name
