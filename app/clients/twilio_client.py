from __future__ import annotations

from twilio.rest import Client

from app.core.config import Settings


class TwilioClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def send_sms(self, to_number: str, body: str) -> str | None:
        if not (
            self.settings.twilio_account_sid
            and self.settings.twilio_auth_token
            and self.settings.twilio_from_number
            and to_number
        ):
            return None
        client = Client(self.settings.twilio_account_sid, self.settings.twilio_auth_token)
        message = client.messages.create(body=body, from_=self.settings.twilio_from_number, to=to_number)
        return message.sid
