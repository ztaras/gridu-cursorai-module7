from app.extensions import db
from app.utils import utcnow


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(
        db.Integer, db.ForeignKey("tickets.id"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    content = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    ticket = db.relationship("Ticket", back_populates="comments")
    user = db.relationship("User", back_populates="comments")
    attachments = db.relationship("Attachment", back_populates="comment")

    def __repr__(self):
        return f"<Comment {self.id} on Ticket {self.ticket_id}>"
