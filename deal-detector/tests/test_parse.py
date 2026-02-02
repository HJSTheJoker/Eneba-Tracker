from pathlib import Path

import pytest

from app.eneba_parse import parse_deal

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_listing_extracts_face_and_price() -> None:
    html = load_fixture("eneba_listing_sample.html")
    deal = parse_deal(html, ["itunes"])
    assert deal is not None
    assert deal.face_value == 20.0
    assert deal.face_currency == "GBP"
    assert deal.price_value == 16.99
    assert deal.price_currency == "GBP"
    assert pytest.approx(deal.discount, rel=1e-3) == (20.0 - 16.99) / 20.0


def test_parse_product_discount_threshold() -> None:
    html = load_fixture("eneba_product_sample.html")
    deal = parse_deal(html, ["itunes"])
    assert deal is not None
    assert deal.face_value == 50.0
    assert deal.price_value == 42.50
    assert pytest.approx(deal.discount, rel=1e-3) == (50.0 - 42.5) / 50.0


def test_keyword_filtering() -> None:
    html = load_fixture("eneba_listing_sample.html")
    deal = parse_deal(html, ["steam"])
    assert deal is None


def test_currency_mismatch_skips() -> None:
    html = """
    <html>
      <head><title>Apple iTunes Gift Card 10 GBP</title></head>
      <body>From 9.00 EUR</body>
    </html>
    """
    deal = parse_deal(html, ["itunes"])
    assert deal is None
