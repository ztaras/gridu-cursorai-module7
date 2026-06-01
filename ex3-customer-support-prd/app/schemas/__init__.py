from marshmallow import Schema, ValidationError, fields, validate, validates, validates_schema

from app.utils import (
    TICKET_CATEGORIES,
    TICKET_PRIORITIES,
    TICKET_STATUSES,
    USER_ROLES,
    validate_description,
    validate_email_rfc5322,
    validate_subject,
)


class UserSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=1, max=120))
    email = fields.Email(required=True)
    role = fields.Str(dump_only=True)
    availability_status = fields.Str(dump_only=True)
    expertise_areas = fields.List(fields.Str(), dump_only=True)
    created_at = fields.DateTime(dump_only=True)


class UserRegisterSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=120))
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=8, max=128))
    role = fields.Str(load_default="customer", validate=validate.OneOf(USER_ROLES))

    @validates("email")
    def validate_email_field(self, value, **kwargs):
        try:
            validate_email_rfc5322(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc


class UserLoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=1))


class TokenResponseSchema(Schema):
    access_token = fields.Str()
    token_type = fields.Str()


class AttachmentSchema(Schema):
    id = fields.Int(dump_only=True)
    filename = fields.Str()
    file_size = fields.Int()
    file_type = fields.Str()
    uploaded_at = fields.DateTime(dump_only=True)


class CommentSchema(Schema):
    id = fields.Int(dump_only=True)
    ticket_id = fields.Int(dump_only=True)
    user_id = fields.Int(dump_only=True)
    user = fields.Nested(UserSchema, dump_only=True)
    content = fields.Str(required=True)
    is_internal = fields.Bool(load_default=False)
    created_at = fields.DateTime(dump_only=True)


class CommentCreateSchema(Schema):
    content = fields.Str(required=True, validate=validate.Length(min=1, max=5000))
    is_internal = fields.Bool(load_default=False)


class AssignmentSchema(Schema):
    id = fields.Int(dump_only=True)
    assigned_to_id = fields.Int()
    assigned_by_id = fields.Int()
    assigned_to = fields.Nested(UserSchema, dump_only=True)
    assigned_by = fields.Nested(UserSchema, dump_only=True)
    assigned_at = fields.DateTime(dump_only=True)


class StatusHistorySchema(Schema):
    id = fields.Int(dump_only=True)
    old_status = fields.Str()
    new_status = fields.Str()
    changed_by_id = fields.Int()
    changed_by = fields.Nested(UserSchema, dump_only=True)
    changed_at = fields.DateTime(dump_only=True)


class TicketSchema(Schema):
    id = fields.Int(dump_only=True)
    ticket_number = fields.Str(dump_only=True)
    subject = fields.Str()
    description = fields.Str()
    status = fields.Str()
    priority = fields.Str()
    category = fields.Str()
    customer_email = fields.Email()
    customer_id = fields.Int(dump_only=True, allow_none=True)
    assigned_to_id = fields.Int(dump_only=True, allow_none=True)
    assigned_agent = fields.Nested(UserSchema, dump_only=True, allow_none=True)
    attachments = fields.List(fields.Nested(AttachmentSchema), dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)
    resolved_at = fields.DateTime(dump_only=True, allow_none=True)
    closed_at = fields.DateTime(dump_only=True, allow_none=True)


class TicketCreateSchema(Schema):
    subject = fields.Str(required=True)
    description = fields.Str(required=True)
    priority = fields.Str(
        load_default="medium",
        validate=validate.OneOf(TICKET_PRIORITIES),
    )
    category = fields.Str(
        required=True,
        validate=validate.OneOf(TICKET_CATEGORIES),
    )
    customer_email = fields.Email(required=True)

    @validates("subject")
    def validate_subject_field(self, value, **kwargs):
        try:
            validate_subject(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    @validates("description")
    def validate_description_field(self, value, **kwargs):
        try:
            validate_description(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    @validates("customer_email")
    def validate_customer_email(self, value, **kwargs):
        try:
            validate_email_rfc5322(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc


class TicketUpdateSchema(Schema):
    subject = fields.Str()
    description = fields.Str()

    @validates("subject")
    def validate_subject_field(self, value, **kwargs):
        if value is not None:
            try:
                validate_subject(value)
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc

    @validates("description")
    def validate_description_field(self, value, **kwargs):
        if value is not None:
            try:
                validate_description(value)
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc


class StatusUpdateSchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(TICKET_STATUSES))


class AssignTicketSchema(Schema):
    agent_id = fields.Int(required=False, allow_none=True)
    auto_assign = fields.Bool(load_default=False)

    @validates_schema
    def validate_assign(self, data, **kwargs):
        if not data.get("auto_assign") and not data.get("agent_id"):
            raise ValidationError(
                "agent_id is required when auto_assign is false",
                field_name="agent_id",
            )


class TicketListQuerySchema(Schema):
    status = fields.Str(validate=validate.OneOf(TICKET_STATUSES))
    priority = fields.Str(validate=validate.OneOf(TICKET_PRIORITIES))
    category = fields.Str(validate=validate.OneOf(TICKET_CATEGORIES))
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))


class PaginationSchema(Schema):
    page = fields.Int()
    per_page = fields.Int()
    total = fields.Int()
    pages = fields.Int()


class TicketListSchema(Schema):
    items = fields.List(fields.Nested(TicketSchema))
    pagination = fields.Nested(PaginationSchema)
