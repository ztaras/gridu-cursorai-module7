import os

from flask import current_app, request
from flask.views import MethodView
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint

from app.auth_utils import admin_required, agent_or_admin_required, get_current_user
from app.errors import APIError
from app.extensions import db, limiter
from app.models import Attachment, Comment, Ticket, User
from app.schemas import (
    AssignTicketSchema,
    AssignmentSchema,
    CommentCreateSchema,
    CommentSchema,
    StatusHistorySchema,
    StatusUpdateSchema,
    TicketCreateSchema,
    TicketListQuerySchema,
    TicketListSchema,
    TicketSchema,
    TicketUpdateSchema,
)
from app.services.email_service import notify_new_comment, notify_ticket_created
from app.services.ticket_service import (
    assign_ticket,
    auto_assign_ticket,
    can_access_ticket,
    generate_ticket_number,
    update_ticket_status,
)
from app.utils import save_upload, sanitize_text, validate_description, validate_subject

tickets_bp = Blueprint("tickets", __name__, url_prefix="/api/tickets", description="Tickets")


def _get_ticket_or_404(ticket_id: int) -> Ticket:
    ticket = db.session.get(Ticket, ticket_id)
    if not ticket:
        raise APIError("Ticket not found", status_code=404, code="NOT_FOUND")
    return ticket


def _check_ticket_access(ticket: Ticket) -> User:
    user = get_current_user()
    if not can_access_ticket(user, ticket):
        raise APIError(
            "Insufficient permissions",
            status_code=403,
            code="FORBIDDEN",
        )
    return user


def _serialize_ticket(ticket: Ticket) -> dict:
    return {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "subject": ticket.subject,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority,
        "category": ticket.category,
        "customer_email": ticket.customer_email,
        "customer_id": ticket.customer_id,
        "assigned_to_id": ticket.assigned_to_id,
        "assigned_agent": (
            {
                "id": ticket.assigned_agent.id,
                "name": ticket.assigned_agent.name,
                "email": ticket.assigned_agent.email,
                "role": ticket.assigned_agent.role,
            }
            if ticket.assigned_agent
            else None
        ),
        "attachments": [
            {
                "id": a.id,
                "filename": a.filename,
                "file_size": a.file_size,
                "file_type": a.file_type,
                "uploaded_at": a.uploaded_at.isoformat(),
            }
            for a in ticket.attachments
        ],
        "created_at": ticket.created_at.isoformat(),
        "updated_at": ticket.updated_at.isoformat(),
        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
        "closed_at": ticket.closed_at.isoformat() if ticket.closed_at else None,
    }


def _handle_attachments(ticket: Ticket, files) -> None:
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    allowed = current_app.config["ALLOWED_EXTENSIONS"]
    max_size = current_app.config["MAX_ATTACHMENT_SIZE"]
    max_files = current_app.config["MAX_ATTACHMENTS"]

    if len(files) > max_files:
        raise APIError(
            f"Maximum {max_files} attachments allowed",
            status_code=400,
            code="VALIDATION_ERROR",
            errors={"attachments": [f"Maximum {max_files} files allowed"]},
        )

    for file in files:
        if not file or not file.filename:
            continue
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)
        if size > max_size:
            raise APIError(
                "File exceeds maximum size of 5MB",
                status_code=400,
                code="VALIDATION_ERROR",
                errors={"attachments": ["Each file must be 5MB or less"]},
            )
        try:
            file_info = save_upload(file, upload_folder, allowed)
        except ValueError as exc:
            raise APIError(
                str(exc),
                status_code=400,
                code="VALIDATION_ERROR",
                errors={"attachments": [str(exc)]},
            ) from exc

        attachment = Attachment(
            ticket_id=ticket.id,
            filename=file_info["filename"],
            file_path=file_info["file_path"],
            file_size=file_info["file_size"],
            file_type=file_info["file_type"],
        )
        db.session.add(attachment)


@tickets_bp.route("")
class TicketListView(MethodView):
    @jwt_required()
    @limiter.limit("100 per minute")
    @tickets_bp.arguments(TicketListQuerySchema, location="query")
    def get(self, query):
        user = get_current_user()
        q = Ticket.query

        if user.is_customer():
            q = q.filter(
                db.or_(
                    Ticket.customer_id == user.id,
                    Ticket.customer_email == user.email,
                )
            )
        elif user.is_agent():
            q = q.filter(
                db.or_(
                    Ticket.assigned_to_id == user.id,
                    db.and_(
                        Ticket.status == "open",
                        Ticket.assigned_to_id.is_(None),
                    ),
                )
            )

        if query.get("status"):
            q = q.filter(Ticket.status == query["status"])
        if query.get("priority"):
            q = q.filter(Ticket.priority == query["priority"])
        if query.get("category"):
            q = q.filter(Ticket.category == query["category"])

        page = query.get("page", 1)
        per_page = query.get("per_page", 20)
        pagination = q.order_by(Ticket.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

        return {
            "items": [_serialize_ticket(t) for t in pagination.items],
            "pagination": {
                "page": pagination.page,
                "per_page": pagination.per_page,
                "total": pagination.total,
                "pages": pagination.pages,
            },
        }

    @jwt_required()
    @limiter.limit("100 per minute")
    def post(self):
        user = get_current_user()

        if request.content_type and "multipart/form-data" in request.content_type:
            data = {
                "subject": request.form.get("subject", ""),
                "description": request.form.get("description", ""),
                "priority": request.form.get("priority", "medium"),
                "category": request.form.get("category", ""),
                "customer_email": request.form.get("customer_email", ""),
            }
            schema = TicketCreateSchema()
            errors = schema.validate(data)
            if errors:
                raise APIError(
                    "Input validation failed",
                    status_code=400,
                    code="VALIDATION_ERROR",
                    errors=errors,
                )
            data = schema.load(data)
            files = request.files.getlist("attachments")
        else:
            schema = TicketCreateSchema()
            json_data = request.get_json(silent=True) or {}
            errors = schema.validate(json_data)
            if errors:
                raise APIError(
                    "Input validation failed",
                    status_code=400,
                    code="VALIDATION_ERROR",
                    errors=errors,
                )
            data = schema.load(json_data)
            files = []

        ticket = Ticket(
            ticket_number=generate_ticket_number(),
            subject=validate_subject(data["subject"]),
            description=validate_description(data["description"]),
            priority=data["priority"],
            category=data["category"],
            customer_email=data["customer_email"],
            customer_id=user.id,
            status="open",
        )
        db.session.add(ticket)
        db.session.flush()

        if files:
            _handle_attachments(ticket, files)

        db.session.commit()
        notify_ticket_created(ticket)
        return _serialize_ticket(ticket), 201


@tickets_bp.route("/<int:ticket_id>")
class TicketDetailView(MethodView):
    @jwt_required()
    @limiter.limit("100 per minute")
    def get(self, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        _check_ticket_access(ticket)
        return _serialize_ticket(ticket)

    @jwt_required()
    @limiter.limit("100 per minute")
    @tickets_bp.arguments(TicketUpdateSchema)
    def put(self, data, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        user = _check_ticket_access(ticket)

        if user.is_customer() and ticket.customer_id != user.id:
            raise APIError(
                "Insufficient permissions",
                status_code=403,
                code="FORBIDDEN",
            )

        if "subject" in data:
            ticket.subject = validate_subject(data["subject"])
        if "description" in data:
            ticket.description = validate_description(data["description"])

        db.session.commit()
        return _serialize_ticket(ticket)

    @admin_required
    @limiter.limit("100 per minute")
    def delete(self, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        db.session.delete(ticket)
        db.session.commit()
        return {"message": "Ticket deleted successfully"}, 200


@tickets_bp.route("/<int:ticket_id>/status")
class TicketStatusView(MethodView):
    @agent_or_admin_required
    @limiter.limit("100 per minute")
    @tickets_bp.arguments(StatusUpdateSchema)
    def put(self, data, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        user = get_current_user()

        if user.is_agent() and ticket.assigned_to_id != user.id:
            raise APIError(
                "Insufficient permissions",
                status_code=403,
                code="FORBIDDEN",
            )

        try:
            update_ticket_status(ticket, data["status"], user)
        except ValueError as exc:
            raise APIError(
                str(exc),
                status_code=400,
                code="VALIDATION_ERROR",
                errors={"status": [str(exc)]},
            ) from exc

        db.session.commit()
        return _serialize_ticket(ticket)


@tickets_bp.route("/<int:ticket_id>/assign")
class TicketAssignView(MethodView):
    @admin_required
    @limiter.limit("100 per minute")
    @tickets_bp.arguments(AssignTicketSchema)
    def post(self, data, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        admin = get_current_user()

        if data.get("auto_assign"):
            agent = auto_assign_ticket(ticket, admin)
            if not agent:
                raise APIError(
                    "No available agents for auto-assignment",
                    status_code=409,
                    code="CONFLICT",
                )
        else:
            agent = db.session.get(User, data["agent_id"])
            if not agent:
                raise APIError(
                    "Agent not found",
                    status_code=404,
                    code="NOT_FOUND",
                )
            try:
                assign_ticket(ticket, agent, admin)
            except ValueError as exc:
                raise APIError(
                    str(exc),
                    status_code=400,
                    code="VALIDATION_ERROR",
                    errors={"agent_id": [str(exc)]},
                ) from exc

        db.session.commit()
        return _serialize_ticket(ticket)


@tickets_bp.route("/<int:ticket_id>/comments")
class TicketCommentsView(MethodView):
    @jwt_required()
    @limiter.limit("100 per minute")
    def get(self, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        user = _check_ticket_access(ticket)

        comments = ticket.comments.order_by(Comment.created_at.asc()).all()
        result = []
        for comment in comments:
            if comment.is_internal and user.is_customer():
                continue
            result.append(
                {
                    "id": comment.id,
                    "ticket_id": comment.ticket_id,
                    "user_id": comment.user_id,
                    "user": {
                        "id": comment.user.id,
                        "name": comment.user.name,
                        "email": comment.user.email,
                        "role": comment.user.role,
                    },
                    "content": comment.content,
                    "is_internal": comment.is_internal,
                    "created_at": comment.created_at.isoformat(),
                }
            )
        return result

    @jwt_required()
    @limiter.limit("100 per minute")
    @tickets_bp.arguments(CommentCreateSchema)
    def post(self, data, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        user = _check_ticket_access(ticket)

        is_internal = data.get("is_internal", False)
        if is_internal and user.is_customer():
            raise APIError(
                "Customers cannot create internal comments",
                status_code=403,
                code="FORBIDDEN",
            )

        content = sanitize_text(data["content"].strip())
        if not content:
            raise APIError(
                "Comment content is required",
                status_code=400,
                code="VALIDATION_ERROR",
                errors={"content": ["Comment content is required"]},
            )

        comment = Comment(
            ticket_id=ticket.id,
            user_id=user.id,
            content=content,
            is_internal=is_internal,
        )
        db.session.add(comment)
        db.session.commit()

        notify_new_comment(ticket, comment, user)

        return {
            "id": comment.id,
            "ticket_id": comment.ticket_id,
            "user_id": comment.user_id,
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
            },
            "content": comment.content,
            "is_internal": comment.is_internal,
            "created_at": comment.created_at.isoformat(),
        }, 201


@tickets_bp.route("/<int:ticket_id>/history")
class TicketHistoryView(MethodView):
    @jwt_required()
    @limiter.limit("100 per minute")
    def get(self, ticket_id):
        ticket = _get_ticket_or_404(ticket_id)
        _check_ticket_access(ticket)

        history = []
        for entry in ticket.status_history:
            history.append(
                {
                    "id": entry.id,
                    "old_status": entry.old_status,
                    "new_status": entry.new_status,
                    "changed_by_id": entry.changed_by_id,
                    "changed_by": {
                        "id": entry.changed_by.id,
                        "name": entry.changed_by.name,
                        "email": entry.changed_by.email,
                    },
                    "changed_at": entry.changed_at.isoformat(),
                }
            )

        for assignment in ticket.assignments:
            history.append(
                {
                    "type": "assignment",
                    "assigned_to": {
                        "id": assignment.assigned_to.id,
                        "name": assignment.assigned_to.name,
                        "email": assignment.assigned_to.email,
                    },
                    "assigned_by": {
                        "id": assignment.assigned_by.id,
                        "name": assignment.assigned_by.name,
                        "email": assignment.assigned_by.email,
                    },
                    "assigned_at": assignment.assigned_at.isoformat(),
                }
            )

        history.sort(key=lambda x: x.get("changed_at") or x.get("assigned_at"))
        return history
