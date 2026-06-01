from datetime import timedelta

from sqlalchemy import func

from app.extensions import db
from app.models import Assignment, StatusHistory, Ticket, User
from app.services.email_service import (
    notify_status_changed,
    notify_ticket_assigned,
)
from app.utils import utcnow

STATUS_TRANSITIONS = {
    "open": {"assigned", "closed"},
    "assigned": {"in_progress", "closed"},
    "in_progress": {"waiting", "resolved", "closed"},
    "waiting": {"in_progress"},
    "resolved": {"closed", "reopened"},
    "closed": {"reopened"},
    "reopened": {"in_progress"},
}

REOPEN_WINDOW_DAYS = 7


def generate_ticket_number() -> str:
    today = utcnow().strftime("%Y%m%d")
    prefix = f"TICK-{today}-"
    last = (
        Ticket.query.filter(Ticket.ticket_number.like(f"{prefix}%"))
        .order_by(Ticket.ticket_number.desc())
        .first()
    )
    if last:
        seq = int(last.ticket_number.split("-")[-1]) + 1
    else:
        seq = 1
    return f"{prefix}{seq:04d}"


def validate_status_transition(ticket: Ticket, new_status: str) -> None:
    allowed = STATUS_TRANSITIONS.get(ticket.status, set())
    if new_status not in allowed:
        raise ValueError(
            f"Cannot transition from '{ticket.status}' to '{new_status}'."
        )

    if ticket.status == "closed" and new_status == "reopened":
        if not ticket.closed_at:
            raise ValueError("Ticket has no closed date.")
        cutoff = ticket.closed_at + timedelta(days=REOPEN_WINDOW_DAYS)
        if utcnow() > cutoff:
            raise ValueError(
                "Tickets can only be reopened within 7 days of closing."
            )


def log_status_change(ticket: Ticket, old_status: str, new_status: str, user: User):
    history = StatusHistory(
        ticket_id=ticket.id,
        old_status=old_status,
        new_status=new_status,
        changed_by_id=user.id,
    )
    db.session.add(history)


def update_ticket_status(ticket: Ticket, new_status: str, user: User) -> Ticket:
    validate_status_transition(ticket, new_status)
    old_status = ticket.status
    ticket.status = new_status
    ticket.updated_at = utcnow()

    if new_status == "resolved":
        ticket.resolved_at = utcnow()
    elif new_status == "closed":
        ticket.closed_at = utcnow()

    log_status_change(ticket, old_status, new_status, user)
    notify_status_changed(ticket, old_status, new_status)
    return ticket


def find_best_agent(category: str) -> User | None:
    """Auto-assign based on workload, category expertise, and availability."""
    agents = User.query.filter(
        User.role == "agent",
        User.availability_status == "available",
    ).all()

    if not agents:
        agents = User.query.filter(User.role == "agent").all()

    if not agents:
        return None

    def score(agent: User) -> tuple:
        open_count = Ticket.query.filter(
            Ticket.assigned_to_id == agent.id,
            Ticket.status.in_(["assigned", "in_progress", "waiting"]),
        ).count()
        has_expertise = category in (agent.expertise_areas or [])
        is_available = agent.availability_status == "available"
        return (not is_available, not has_expertise, open_count)

    return min(agents, key=score)


def assign_ticket(
    ticket: Ticket,
    agent: User,
    assigned_by: User,
    *,
    auto: bool = False,
) -> Assignment:
    if agent.role != "agent":
        raise ValueError("Tickets can only be assigned to support agents.")

    assignment = Assignment(
        ticket_id=ticket.id,
        assigned_to_id=agent.id,
        assigned_by_id=assigned_by.id if not auto else assigned_by.id,
    )
    db.session.add(assignment)

    ticket.assigned_to_id = agent.id
    ticket.updated_at = utcnow()

    if ticket.status == "open":
        old_status = ticket.status
        ticket.status = "assigned"
        log_status_change(ticket, old_status, "assigned", assigned_by)

    db.session.flush()
    notify_ticket_assigned(ticket, agent)
    return assignment


def auto_assign_ticket(ticket: Ticket, system_user: User) -> User | None:
    agent = find_best_agent(ticket.category)
    if not agent:
        return None
    assign_ticket(ticket, agent, system_user, auto=True)
    return agent


def can_access_ticket(user: User, ticket: Ticket) -> bool:
    if user.is_admin():
        return True
    if user.is_agent():
        if ticket.assigned_to_id == user.id:
            return True
        if ticket.status == "open" and ticket.assigned_to_id is None:
            return True
        return False
    if user.is_customer():
        return ticket.customer_id == user.id or ticket.customer_email == user.email
    return False
