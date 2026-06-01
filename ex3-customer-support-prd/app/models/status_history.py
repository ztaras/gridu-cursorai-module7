from app.extensions import db
from app.utils import utcnow


class StatusHistory(db.Model):
    __tablename__ = "status_history"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(
        db.Integer, db.ForeignKey("tickets.id"), nullable=False, index=True
    )
    old_status = db.Column(db.String(20), nullable=True)
    new_status = db.Column(db.String(20), nullable=False)
    changed_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False
    )
    changed_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    ticket = db.relationship("Ticket", back_populates="status_history")
    changed_by = db.relationship("User")

    def __repr__(self):
        return f"<StatusHistory ticket={self.ticket_id} {self.old_status}->{self.new_status}>"
