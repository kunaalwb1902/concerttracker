from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from bs4 import BeautifulSoup


PRICE_PATTERN = re.compile(r"\$\s?(?P<amount>\d{1,4}(?:,\d{3})?(?:\.\d{2})?)")
NUMERIC_PRICE_PATTERN = re.compile(r"^\s?(?P<amount>\d{1,4}(?:,\d{3})?(?:\.\d{2})?)\s?$")
LOW_PRICE_WORDS = ("lowest", "from", "starting", "starts", "get in", "tickets from")


@dataclass
class PriceExtractionResult:
    min_price: Optional[float]
    currency: str
    confidence: str
    source_text: Optional[str]
    reason: str


def extract_visible_lowest_price(html: str) -> PriceExtractionResult:
    soup = BeautifulSoup(html, "html.parser")

    structured = _extract_structured_price(soup)
    if structured:
        return structured

    candidates = _visible_price_candidates(soup)
    if not candidates:
        return PriceExtractionResult(
            min_price=None,
            currency="USD",
            confidence="none",
            source_text=None,
            reason="No visible dollar prices were found in the provided HTML.",
        )

    labeled = [candidate for candidate in candidates if _looks_like_low_price_label(candidate[1])]
    if labeled:
        amount, text = min(labeled, key=lambda item: item[0])
        return PriceExtractionResult(
            min_price=amount,
            currency="USD",
            confidence="medium",
            source_text=text,
            reason="Found a visible price near wording that suggests a lowest or starting price.",
        )

    amount, text = min(candidates, key=lambda item: item[0])
    return PriceExtractionResult(
        min_price=amount,
        currency="USD",
        confidence="low",
        source_text=text,
        reason="Found visible dollar prices, but no nearby wording confirmed this was the lowest price.",
    )


def _extract_structured_price(soup: BeautifulSoup) -> PriceExtractionResult | None:
    for selector in (
        "[itemprop='lowPrice']",
        "[itemprop='lowprice']",
        "[data-low-price]",
        "[data-testid*='price']",
        "[class*='price']",
    ):
        for node in soup.select(selector):
            text = node.get("content") or node.get("data-low-price") or node.get_text(" ", strip=True)
            price = _first_price(text)
            if price is not None:
                return PriceExtractionResult(
                    min_price=price,
                    currency="USD",
                    confidence="high",
                    source_text=node.get_text(" ", strip=True) or text,
                    reason=f"Found a price in structured selector {selector}.",
                )
    return None


def _visible_price_candidates(soup: BeautifulSoup) -> list[tuple[float, str]]:
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    candidates: list[tuple[float, str]] = []
    for node in soup.find_all(string=PRICE_PATTERN):
        parent_text = node.parent.get_text(" ", strip=True) if node.parent else str(node)
        price = _first_price(parent_text)
        if price is not None:
            candidates.append((price, parent_text))
    return candidates


def _first_price(text: str | None) -> Optional[float]:
    if not text:
        return None
    match = PRICE_PATTERN.search(text)
    if not match:
        match = NUMERIC_PRICE_PATTERN.search(text)
    if not match:
        return None
    return float(match.group("amount").replace(",", ""))


def _looks_like_low_price_label(text: str) -> bool:
    normalized = text.lower()
    return any(word in normalized for word in LOW_PRICE_WORDS)
