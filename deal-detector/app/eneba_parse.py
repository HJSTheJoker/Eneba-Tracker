import re
from dataclasses import dataclass
from typing import Iterable, Optional

from bs4 import BeautifulSoup

CURRENCY_SYMBOLS = {
    "£": "GBP",
    "€": "EUR",
    "$": "USD",
    "zł": "PLN",
    "zl": "PLN",
}

FACE_VALUE_REGEX = re.compile(r"(\d+(?:\.\d+)?)\s*(GBP|EUR|USD|PLN)", re.IGNORECASE)
FROM_PRICE_REGEX = re.compile(
    r"From\s*(?:(?P<symbol>[£€$]|zł)\s*)?(?P<amount>\d+(?:\.\d+)?)\s*(?P<code>GBP|EUR|USD|PLN)?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Deal:
    title: str
    face_value: float
    face_currency: str
    price_value: float
    price_currency: str
    discount: float


def normalize_currency(code_or_symbol: Optional[str]) -> Optional[str]:
    if not code_or_symbol:
        return None
    upper = code_or_symbol.upper()
    if upper in {"GBP", "EUR", "USD", "PLN"}:
        return upper
    return CURRENCY_SYMBOLS.get(code_or_symbol)


def extract_face_value(title: str) -> Optional[tuple[float, str]]:
    match = FACE_VALUE_REGEX.search(title)
    if not match:
        return None
    return float(match.group(1)), match.group(2).upper()


def extract_from_price(text: str) -> Optional[tuple[float, Optional[str]]]:
    match = FROM_PRICE_REGEX.search(text)
    if not match:
        return None
    amount = float(match.group("amount"))
    currency = normalize_currency(match.group("code") or match.group("symbol"))
    return amount, currency


def keyword_match(title: str, keywords: Iterable[str]) -> bool:
    lowered = title.lower()
    return any(keyword.lower() in lowered for keyword in keywords if keyword.strip())


def parse_deal(html: str, keywords: Iterable[str]) -> Optional[Deal]:
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    elif soup.h1:
        title = soup.h1.get_text(strip=True)

    if not title:
        return None

    if not keyword_match(title, keywords):
        return None

    face = extract_face_value(title)
    if not face:
        return None

    face_value, face_currency = face

    text = soup.get_text(" ", strip=True)
    from_price = extract_from_price(text)
    if not from_price:
        return None

    price_value, price_currency = from_price
    price_currency = price_currency or face_currency

    if price_currency != face_currency:
        return None

    discount = (face_value - price_value) / face_value
    discount = max(0.0, min(1.0, discount))

    return Deal(
        title=title,
        face_value=face_value,
        face_currency=face_currency,
        price_value=price_value,
        price_currency=price_currency,
        discount=discount,
    )
