import os
import re
import uuid
from datetime import datetime, timezone

import bleach
from email_validator import EmailNotValidError, validate_email
from werkzeug.utils import secure_filename

SUBJECT_PATTERN = re.compile(r"^[\w\s.,!?'\-:;()\"@#$%&*+/=]+$", re.UNICODE)

TICKET_PRIORITIES = ("low", "medium", "high", "urgent")
TICKET_CATEGORIES = ("technical", "billing", "general", "feature_request")
TICKET_STATUSES = (
    "open",
    "assigned",
    "in_progress",
    "waiting",
    "resolved",
    "closed",
    "reopened",
)
USER_ROLES = ("customer", "agent", "admin")
AVAILABILITY_STATUSES = ("available", "busy", "offline")


def utcnow():
    return datetime.now(timezone.utc)


def sanitize_text(text: str) -> str:
    if not text:
        return text
    return bleach.clean(text, tags=[], attributes={}, strip=True)


def validate_email_rfc5322(email: str) -> str:
    try:
        result = validate_email(email, check_deliverability=False)
        return result.normalized
    except EmailNotValidError as exc:
        raise ValueError(str(exc)) from exc


def validate_subject(subject: str) -> str:
    subject = subject.strip()
    if len(subject) < 5 or len(subject) > 200:
        raise ValueError("Subject must be between 5 and 200 characters.")
    if not SUBJECT_PATTERN.match(subject):
        raise ValueError(
            "Subject may only contain alphanumeric characters and common punctuation."
        )
    return sanitize_text(subject)


def validate_description(description: str) -> str:
    description = description.strip()
    if len(description) < 20:
        raise ValueError("Description must be at least 20 characters.")
    if len(description) > 5000:
        raise ValueError("Description must not exceed 5000 characters.")
    return sanitize_text(description)


def allowed_file(filename: str, allowed_extensions: set) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in allowed_extensions
    )


def save_upload(file, upload_folder: str, allowed_extensions: set) -> dict:
    filename = secure_filename(file.filename)
    if not filename:
        raise ValueError("Invalid filename.")
    if not allowed_file(filename, allowed_extensions):
        raise ValueError(
            "File type not allowed. Allowed: .pdf, .jpg, .png, .doc, .docx"
        )

    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)

    ext = filename.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, unique_name)
    file.save(file_path)

    return {
        "filename": filename,
        "file_path": file_path,
        "file_size": size,
        "file_type": ext,
    }
