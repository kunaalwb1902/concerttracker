from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.discovery_task import DiscoveryTask
from app.models.enums import DiscoveryTaskStatus, ProviderName


class DiscoveryTaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def enqueue_unique(
        self,
        *,
        artist_id: int,
        provider: ProviderName,
        reason: str,
        run_after: datetime,
        context: dict | None = None,
    ) -> bool:
        existing = self.db.scalar(
            select(DiscoveryTask).where(
                DiscoveryTask.artist_id == artist_id,
                DiscoveryTask.provider == provider,
                DiscoveryTask.reason == reason,
                DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
            )
        )
        if existing:
            if run_after < existing.run_after:
                existing.run_after = run_after
            existing.context = context or existing.context
            return False
        self.db.add(
            DiscoveryTask(
                artist_id=artist_id,
                provider=provider,
                reason=reason,
                run_after=run_after,
                context=context or {},
            )
        )
        return True

    def due_tasks(self, now: datetime) -> list[DiscoveryTask]:
        return list(
            self.db.scalars(
                select(DiscoveryTask).where(
                    DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
                    DiscoveryTask.run_after <= now,
                )
            )
        )

    def list_pending(self) -> list[DiscoveryTask]:
        return list(
            self.db.scalars(
                select(DiscoveryTask)
                .where(
                    DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
                    DiscoveryTask.reason != "source_request_failed",
                )
                .order_by(DiscoveryTask.run_after.asc())
            )
        )

    def dismiss_source_failures(self) -> int:
        tasks = list(
            self.db.scalars(
                select(DiscoveryTask).where(
                    DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
                    DiscoveryTask.reason == "source_request_failed",
                )
            )
        )
        for task in tasks:
            task.status = DiscoveryTaskStatus.FAILED
        return len(tasks)

    def list_pending_for_artist(self, artist_id: int) -> list[DiscoveryTask]:
        return list(
            self.db.scalars(
                select(DiscoveryTask)
                .where(
                    DiscoveryTask.artist_id == artist_id,
                    DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
                    DiscoveryTask.reason != "source_request_failed",
                )
                .order_by(DiscoveryTask.run_after.asc())
            )
        )

    def complete_for_artist_provider(self, *, artist_id: int, provider: ProviderName) -> int:
        tasks = list(
            self.db.scalars(
                select(DiscoveryTask).where(
                    DiscoveryTask.artist_id == artist_id,
                    DiscoveryTask.provider == provider,
                    DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
                )
            )
        )
        for task in tasks:
            task.status = DiscoveryTaskStatus.COMPLETED
            task.last_error = None
        return len(tasks)

    def mark_due_failed(self, *, artist_id: int, provider: ProviderName, error: str) -> int:
        tasks = list(
            self.db.scalars(
                select(DiscoveryTask).where(
                    DiscoveryTask.artist_id == artist_id,
                    DiscoveryTask.provider == provider,
                    DiscoveryTask.status == DiscoveryTaskStatus.PENDING,
                )
            )
        )
        for task in tasks:
            task.attempt_count += 1
            task.last_error = error[:500]
        return len(tasks)
