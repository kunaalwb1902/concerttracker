from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.clients.sendgrid_client import SendGridClient
from app.core.config import Settings
from app.models.enums import ChannelType, ReminderType
from app.models.event import Event
from app.repositories.alert_repository import AlertRepository
from app.repositories.reminder_repository import ReminderRepository
from app.services.utils import ensure_utc_naive, utc_now_naive


class NotificationAgent:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.sendgrid = SendGridClient(settings)
        self.alert_repository = AlertRepository(db)
        self.reminder_repository = ReminderRepository(db)

    def schedule_event_notifications(self, event: Event) -> int:
        scheduled = 0
        channel = ChannelType.EMAIL
        now = utc_now_naive()
        presale_datetime = ensure_utc_naive(event.presale_datetime)
        general_sale_datetime = ensure_utc_naive(event.general_sale_datetime)
        if self.reminder_repository.ensure_job(
            event_id=event.id,
            reminder_type=ReminderType.NEW_EVENT,
            channel=channel,
            scheduled_for=now,
        ):
            scheduled += 1
        if presale_datetime:
            for reminder_type, delta in [
                (ReminderType.PRESALE_48H, timedelta(hours=48)),
                (ReminderType.PRESALE_2H, timedelta(hours=2)),
            ]:
                scheduled_for = presale_datetime - delta
                if scheduled_for > now:
                    if self.reminder_repository.ensure_job(
                        event_id=event.id,
                        reminder_type=reminder_type,
                        channel=channel,
                        scheduled_for=scheduled_for,
                    ):
                        scheduled += 1
        if general_sale_datetime and general_sale_datetime > now:
            if self.reminder_repository.ensure_job(
                event_id=event.id,
                reminder_type=ReminderType.GENERAL_SALE,
                channel=channel,
                scheduled_for=general_sale_datetime,
            ):
                scheduled += 1
        return scheduled

    def schedule_daily_digest(self, scheduled_for: datetime) -> None:
        self.reminder_repository.ensure_job(
            event_id=None,
            reminder_type=ReminderType.DAILY_DIGEST,
            channel=ChannelType.EMAIL,
            scheduled_for=scheduled_for,
        )

    def process_due_reminders(self, now: datetime, digest_html: str | None = None) -> int:
        sent = 0
        for job in self.reminder_repository.due_jobs(now):
            recipient = self.settings.alert_email_to
            if not recipient:
                job.sent_at = now
                continue
            if self.alert_repository.already_sent(
                event_id=job.event_id,
                reminder_type=job.reminder_type,
                channel=job.channel,
                recipient=recipient,
            ):
                job.sent_at = now
                continue
            delivery_id = self._dispatch(job, recipient, digest_html)
            self.alert_repository.record(
                event_id=job.event_id,
                reminder_type=job.reminder_type,
                channel=job.channel,
                recipient=recipient,
                delivery_id=delivery_id,
            )
            job.sent_at = now
            sent += 1
        self.db.commit()
        return sent

    def _dispatch(self, job, recipient: str, digest_html: str | None) -> str | None:
        subject = f"Concert tracker: {job.reminder_type.value.replace('_', ' ')}"
        if job.reminder_type == ReminderType.DAILY_DIGEST:
            body = digest_html or "<p>No updates today.</p>"
            return self.sendgrid.send_email(recipient, subject, body)
        event = self.db.get(Event, job.event_id) if job.event_id else None
        body = self._render_event_email(job.reminder_type, event)
        return self.sendgrid.send_email(recipient, subject, body)

    @staticmethod
    def _render_event_email(reminder_type: ReminderType, event: Event | None) -> str:
        if not event:
            return "<p>Concert reminder</p>"
        headline = reminder_type.value.replace("_", " ").title()
        details = [
            f"<p><strong>{event.artist_name}</strong></p>",
            f"<p>{event.venue} - {event.city}</p>",
            f"<p>Event date: {event.event_datetime}</p>",
        ]
        if event.presale_datetime:
            details.append(f"<p>Presale: {event.presale_datetime}</p>")
        if event.general_sale_datetime:
            details.append(f"<p>General sale: {event.general_sale_datetime}</p>")
        if event.ticket_url:
            details.append(f"<p><a href=\"{event.ticket_url}\">Ticket link</a></p>")
        return f"<h1>{headline}</h1>{''.join(details)}"
