"""Validate an application and turn it into the pounds-based inputs the scorecard uses."""
from __future__ import annotations

from . import fx

HOME = ("rent", "mortgage", "own")

# name: (minimum, maximum, required)
RANGES = {
    "annual_income": (0, 10_000_000, True),
    "loan_amount": (0, 5_000_000, True),
    "term_months": (6, 84, True),
    "credit_score": (300, 850, True),
    "credit_utilisation": (0, 1.5, False),
    "missed_payments_12m": (0, 24, True),
    "employment_years": (0, 60, False),
}


def prepare(payload: dict, rates: dict | None = None) -> tuple[dict, list[str]]:
    """Return (applicant, errors). `applicant` is in GBP; errors is empty when the input is usable."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return {}, ["request body must be a JSON object"]
    rates = rates or fx.load_rates()
    clean: dict = {}

    currency = payload.get("currency", "GBP")
    if currency not in rates["rates"]:
        errors.append(f"currency must be one of {', '.join(fx.supported(rates))}")
        currency = "GBP"

    for name, (lo, hi, required) in RANGES.items():
        v = payload.get(name)
        if v is None or v == "":
            if required:
                errors.append(f"{name} is required")
            clean[name] = None
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            errors.append(f"{name} must be a number")
            continue
        if not lo <= v <= hi:
            errors.append(f"{name} must be between {lo} and {hi}")
            continue
        clean[name] = float(v)

    home = payload.get("home_ownership")
    if home not in HOME:
        errors.append(f"home_ownership must be one of {', '.join(HOME)}")
    clean["home_ownership"] = home

    if errors:
        return {}, errors

    income = fx.to_gbp(clean["annual_income"], currency, rates)
    loan = fx.to_gbp(clean["loan_amount"], currency, rates)
    if income <= 0:
        return {}, ["annual_income must be above zero"]
    clean["annual_income"] = round(income, 2)
    clean["loan_amount"] = round(loan, 2)
    clean["term_months"] = int(clean["term_months"])
    clean["missed_payments_12m"] = int(clean["missed_payments_12m"])
    # annualised repayment as a share of income (interest ignored to keep the demo simple)
    clean["repayment_to_income"] = round(loan / clean["term_months"] * 12 / income, 4)
    clean["currency"] = currency
    return clean, []
