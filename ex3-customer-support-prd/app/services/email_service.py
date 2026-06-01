"""Email notification service (logs in dev/test; extensible for production SMTP)."""

_sent_emails: list[dict] = []


def get_sent_emails() -> list[dict]:
    return list(_sent_emails)


def clear_sent_emails() -> None:
    _sent_emails.clear()


def send_email(to: str, subject: str, body: str) -> None:
    _sent_emails.append({"to": to, "subject": subject, "body": body})


def notify_ticket_created(ticket) -> None:
    send_email(
        to=ticket.customer_email,
        subject=f"Support Ticket Created: {ticket.ticket_number}",
        body=(
            f"Your support ticket has been created.\n\n"
            f"Ticket Number: {ticket.ticket_number}\n"
            f"Subject: {ticket.subject}\n"
            f"Status: {ticket.status}\n\n"
            f"We will respond to your request as soon as possible."
        ),
    )


def notify_ticket_assigned(ticket, agent) -> None:
    send_email(
        to=agent.email,
        subject=f"Ticket Assigned: {ticket.ticket_number}",
        body=(
            f"You have been assigned ticket {ticket.ticket_number}.\n\n"
            f"Subject: {ticket.subject}\n"
            f"Priority: {ticket.priority}\n"
            f"Category: {ticket.category}"
        ),
    )


def notify_status_changed(ticket, old_status: str, new_status: str) -> None:
    recipients = {ticket.customer_email}
    if ticket.assigned_agent:
        recipients.add(ticket.assigned_agent.email)

    body = (
        f"Ticket {ticket.ticket_number} status changed.\n\n"
        f"Subject: {ticket.subject}\n"
        f"Previous Status: {old_status}\n"
        f"New Status: {new_status}"
    )
    for recipient in recipients:
        send_email(
            to=recipient,
            subject=f"Ticket Status Update: {ticket.ticket_number}",
            body=body,
        )


def notify_new_comment(ticket, comment, author) -> None:
    if comment.is_internal:
        recipients = set()
        if ticket.assigned_agent:
            recipients.add(ticket.assigned_agent.email)
    else:
        recipients = {ticket.customer_email}
        if ticket.assigned_agent:
            recipients.add(ticket.assigned_agent.email)

    recipients.discard(author.email)

    for recipient in recipients:
        send_email(
            to=recipient,
            subject=f"New Comment on Ticket: {ticket.ticket_number}",
            body=(
                f"A new comment was added to ticket {ticket.ticket_number}.\n\n"
                f"From: {author.name}\n"
                f"Comment: {comment.content}"
            ),
        )
