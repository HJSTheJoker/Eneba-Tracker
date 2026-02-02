from __future__ import annotations

from typing import Iterable

import apprise

from .eneba_parse import Deal


def notify(deal: Deal, urls: Iterable[str]) -> bool:
    notify_urls = [url.strip() for url in urls if url.strip()]
    if not notify_urls:
        return False

    apobj = apprise.Apprise()
    for url in notify_urls:
        apobj.add(url)

    title = f"{deal.title} - {deal.discount * 100:.1f}% off"
    body = (
        f"Face value: {deal.face_value:.2f} {deal.face_currency}\n"
        f"Current price: {deal.price_value:.2f} {deal.price_currency}\n"
        f"Discount: {deal.discount * 100:.1f}%\n"
    )

    return apobj.notify(title=title, body=body)
