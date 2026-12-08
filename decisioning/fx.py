"""Convert an amount to pounds using saved ECB reference rates (units of currency per 1 GBP)."""
from __future__ import annotations

import json
from pathlib import Path

RATES_PATH = Path(__file__).with_name("fx_rates.json")


def load_rates(path: Path | str = RATES_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def supported(rates: dict | None = None) -> list[str]:
    return sorted((rates or load_rates())["rates"])


def to_gbp(amount: float, currency: str, rates: dict | None = None) -> float:
    rates = rates or load_rates()
    rate = rates["rates"].get(currency)
    if rate is None:
        raise ValueError(f"unsupported currency {currency!r}")
    return amount / rate
