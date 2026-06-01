import bcrypt

from app.extensions import db
from app.utils import utcnow


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", index=True)
    availability_status = db.Column(
        db.String(20), nullable=False, default="available"
    )
    expertise_areas = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    assigned_tickets = db.relationship(
        "Ticket",
        back_populates="assigned_agent",
        foreign_keys="Ticket.assigned_to_id",
        lazy="dynamic",
    )
    comments = db.relationship("Comment", back_populates="user", lazy="dynamic")
    assignments_made = db.relationship(
        "Assignment",
        back_populates="assigned_by",
        foreign_keys="Assignment.assigned_by_id",
        lazy="dynamic",
    )
    assignments_received = db.relationship(
        "Assignment",
        back_populates="assigned_to",
        foreign_keys="Assignment.assigned_to_id",
        lazy="dynamic",
    )

    def set_password(self, password: str, rounds: int = 12) -> None:
        self.password_hash = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt(rounds=rounds)
        ).decode("utf-8")

    def check_password(self, password: str) -> bool:
        return bcrypt.checkpw(
            password.encode("utf-8"), self.password_hash.encode("utf-8")
        )

    def is_admin(self) -> bool:
        return self.role == "admin"

    def is_agent(self) -> bool:
        return self.role == "agent"

    def is_customer(self) -> bool:
        return self.role == "customer"

    def __repr__(self):
        return f"<User {self.email}>"
