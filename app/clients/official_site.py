from __future__ import annotations

from bs4 import BeautifulSoup

from app.core.http import HttpClient
from app.services.utils import extract_presale_windows


class OfficialSiteClient:
    def __init__(self, http_client: HttpClient | None = None) -> None:
        self.http_client = http_client or HttpClient()

    def extract_presales(self, url: str) -> list[dict]:
        response = self.http_client.get(url)
        soup = BeautifulSoup(response.text, "html.parser")
        page_text = soup.get_text("\n", strip=True)
        return [
            {
                "sale_type": window.sale_type.value,
                "starts_at": window.starts_at.isoformat() if window.starts_at else None,
                "ends_at": window.ends_at.isoformat() if window.ends_at else None,
                "access_notes": window.access_notes,
                "confidence": window.confidence,
                "source_reference": url,
            }
            for window in extract_presale_windows(page_text, source_reference=url)
        ]
