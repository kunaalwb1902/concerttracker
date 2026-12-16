from app.services.price_scrape_demo import extract_visible_lowest_price


def test_extracts_structured_low_price() -> None:
    html = """
    <html>
      <body>
        <span itemprop="lowPrice" content="86.50">$86.50</span>
      </body>
    </html>
    """

    result = extract_visible_lowest_price(html)

    assert result.min_price == 86.5
    assert result.confidence == "high"


def test_prefers_labeled_starting_price() -> None:
    html = """
    <html>
      <body>
        <div>VIP package $325</div>
        <div>Tickets from $112</div>
      </body>
    </html>
    """

    result = extract_visible_lowest_price(html)

    assert result.min_price == 112
    assert result.confidence == "medium"


def test_returns_low_confidence_when_only_prices_are_visible() -> None:
    html = """
    <html>
      <body>
        <div>Section 101 $180</div>
        <div>Section 204 $95</div>
      </body>
    </html>
    """

    result = extract_visible_lowest_price(html)

    assert result.min_price == 95
    assert result.confidence == "low"
