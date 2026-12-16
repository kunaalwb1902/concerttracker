from __future__ import annotations

from app.models.event import Event
from app.models.enums import PresaleType
from app.services.types import PresaleWindow
from app.services.utils import extract_presale_windows, infer_presale_type


class PresaleDetectionAgent:
    def detect(self, event: Event) -> list[PresaleWindow]:
        windows: list[PresaleWindow] = []
        raw_text = " ".join(
            [
                event.title,
                str(event.raw_payload),
                event.ticket_url,
            ]
        )
        windows.extend(extract_presale_windows(raw_text, source_reference=event.ticket_url))

        if event.presale_datetime:
            windows.append(
                PresaleWindow(
                    sale_type=event.presale_type if event.presale_type != PresaleType.UNKNOWN else infer_presale_type(raw_text),
                    starts_at=event.presale_datetime,
                    confidence="high",
                    source_reference=event.ticket_url,
                )
            )
        if event.general_sale_datetime:
            windows.append(
                PresaleWindow(
                    sale_type=PresaleType.GENERAL,
                    starts_at=event.general_sale_datetime,
                    confidence="high",
                    source_reference=event.ticket_url,
                )
            )
        return self._dedupe_windows(windows)

    @staticmethod
    def _dedupe_windows(windows: list[PresaleWindow]) -> list[PresaleWindow]:
        seen: set[tuple] = set()
        result: list[PresaleWindow] = []
        for window in windows:
            key = (window.sale_type, window.starts_at, window.source_reference)
            if key not in seen:
                seen.add(key)
                result.append(window)
        return result
