from marshmallow import Schema, ValidationError, fields, validate, validates


class UserSchema(Schema):
    class Meta:
        schema_name = "UserResponse"

    id = fields.Int(dump_only=True)
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    is_active = fields.Bool(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class UserRegisterSchema(Schema):
    username = fields.Str(required=True, validate=validate.Length(min=3, max=80))
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=8, max=128))

    @validates("username")
    def validate_username(self, value, **kwargs):
        if not value.replace("_", "").replace("-", "").isalnum():
            raise ValidationError(
                "Username may only contain letters, numbers, hyphens, and underscores."
            )


class UserLoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=1))


class CategorySchema(Schema):
    class Meta:
        schema_name = "CategoryResponse"

    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    slug = fields.Str(dump_only=True)
    description = fields.Str(allow_none=True, validate=validate.Length(max=500))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class CategoryCreateSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    description = fields.Str(allow_none=True, validate=validate.Length(max=500))


class CategoryUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=1, max=100))
    description = fields.Str(allow_none=True, validate=validate.Length(max=500))


class PostSchema(Schema):
    id = fields.Int(dump_only=True)
    title = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    slug = fields.Str(dump_only=True)
    content = fields.Str(required=True, validate=validate.Length(min=1))
    excerpt = fields.Str(allow_none=True, validate=validate.Length(max=500))
    status = fields.Str(
        validate=validate.OneOf(["draft", "published"]),
        load_default="draft",
    )
    author_id = fields.Int(dump_only=True)
    author = fields.Nested(UserSchema, dump_only=True, exclude=("updated_at",))
    category_id = fields.Int(allow_none=True)
    category = fields.Nested(CategorySchema, dump_only=True, exclude=("updated_at",))
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class PostCreateSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    content = fields.Str(required=True, validate=validate.Length(min=1))
    excerpt = fields.Str(allow_none=True, validate=validate.Length(max=500))
    status = fields.Str(
        validate=validate.OneOf(["draft", "published"]),
        load_default="draft",
    )
    category_id = fields.Int(allow_none=True)


class PostUpdateSchema(Schema):
    title = fields.Str(validate=validate.Length(min=1, max=200))
    content = fields.Str(validate=validate.Length(min=1))
    excerpt = fields.Str(allow_none=True, validate=validate.Length(max=500))
    status = fields.Str(validate=validate.OneOf(["draft", "published"]))
    category_id = fields.Int(allow_none=True)


class CommentSchema(Schema):
    id = fields.Int(dump_only=True)
    content = fields.Str(required=True, validate=validate.Length(min=1, max=2000))
    post_id = fields.Int(dump_only=True)
    author_id = fields.Int(dump_only=True)
    author = fields.Nested(UserSchema, dump_only=True, exclude=("updated_at",))
    parent_id = fields.Int(allow_none=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class CommentCreateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=2000))
    parent_id = fields.Int(allow_none=True)


class CommentUpdateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=2000))


class TokenResponseSchema(Schema):
    access_token = fields.Str()
    refresh_token = fields.Str(allow_none=True)
    token_type = fields.Str()


class PaginationSchema(Schema):
    page = fields.Int()
    per_page = fields.Int()
    total = fields.Int()
    pages = fields.Int()


class PostListSchema(Schema):
    items = fields.List(fields.Nested(PostSchema))
    pagination = fields.Nested(PaginationSchema)


class SearchQuerySchema(Schema):
    q = fields.Str(validate=validate.Length(min=1, max=200))
    category = fields.Str(validate=validate.Length(max=120))
    author = fields.Str(validate=validate.Length(max=80))
    status = fields.Str(validate=validate.OneOf(["draft", "published"]))
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=10, validate=validate.Range(min=1, max=100))


class ErrorSchema(Schema):
    message = fields.Str()
    errors = fields.Dict(keys=fields.Str(), values=fields.List(fields.Str()))
