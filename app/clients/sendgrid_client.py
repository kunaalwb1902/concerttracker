from __future__ import annotations

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core.config import Settings


class SendGridClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send_email(self, to_email: str, subject: str, content: str) -> str | None:
        if not (self.settings.sendgrid_api_key and self.settings.sendgrid_from_email and to_email):
            return None
        message = Mail(
            from_email=self.settings.sendgrid_from_email,
            to_emails=to_email,
            subject=subject,
            html_content=content,
        )
        response = SendGridAPIClient(self.settings.sendgrid_api_key).send(message)
        return response.headers.get("X-Message-Id")
