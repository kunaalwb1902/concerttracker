from __future__ import annotations

import logging
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


logger = logging.getLogger(__name__)


class HttpClient:
    def __init__(self, timeout: float = 15.0, user_agent: str = "concert-tracker/1.0") -> None:
        self._client = httpx.Client(
            timeout=timeout,
            headers={"User-Agent": user_agent, "Accept": "application/json, text/html;q=0.9"},
        )

    def close(self) -> None:
        self._client.close()

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def get(self, url: str, *, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> httpx.Response:
        response = self._client.get(url, params=params, headers=headers)
        if response.status_code == 429:
            logger.warning("Rate limited by %s", url)
            response.raise_for_status()
        if response.status_code >= 400:
            logger.warning("HTTP %s for %s", response.status_code, url)
        response.raise_for_status()
        return response

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def post(
        self,
        url: str,
        *,
        data: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        response = self._client.post(url, data=data, json=json, headers=headers)
        response.raise_for_status()
        return response
