from app.extensions import db
from app.utils import TICKET_CATEGORIES, TICKET_PRIORITIES, TICKET_STATUSES, utcnow


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    priority = db.Column(db.String(20), nullable=False, default="medium", index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    customer_email = db.Column(db.String(255), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )
    resolved_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)

    customer = db.relationship(
        "User", foreign_keys=[customer_id], backref="created_tickets"
    )
    assigned_agent = db.relationship(
        "User",
        foreign_keys=[assigned_to_id],
        back_populates="assigned_tickets",
    )
    comments = db.relationship(
        "Comment",
        back_populates="ticket",
        lazy="dynamic",
        order_by="Comment.created_at",
    )
    attachments = db.relationship(
        "Attachment", back_populates="ticket", lazy="dynamic"
    )
    assignments = db.relationship(
        "Assignment",
        back_populates="ticket",
        lazy="dynamic",
        order_by="Assignment.assigned_at",
    )
    status_history = db.relationship(
        "StatusHistory",
        back_populates="ticket",
        lazy="dynamic",
        order_by="StatusHistory.changed_at",
    )

    def __repr__(self):
        return f"<Ticket {self.ticket_number}>"
