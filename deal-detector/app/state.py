import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class AlertRecord:
    price: float
    discount: float
    timestamp: float


class State:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.data: dict[str, dict[str, Any]] = {}

    def load(self) -> None:
        if not self.path.exists():
            self.data = {}
            return
        with self.path.open("r", encoding="utf-8") as handle:
            self.data = json.load(handle)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(self.data, handle, indent=2, sort_keys=True)

    def get_alert(self, url: str) -> AlertRecord | None:
        record = self.data.get(url)
        if not record:
            return None
        return AlertRecord(
            price=float(record.get("price", 0)),
            discount=float(record.get("discount", 0)),
            timestamp=float(record.get("timestamp", 0)),
        )

    def update_alert(self, url: str, price: float, discount: float) -> None:
        self.data[url] = {
            "price": price,
            "discount": discount,
            "timestamp": time.time(),
        }
