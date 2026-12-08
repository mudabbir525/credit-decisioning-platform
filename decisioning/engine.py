"""One function that runs a whole application: validate, convert, score, apply policy, explain."""
from __future__ import annotations

import math
from functools import lru_cache

from . import fx, policy, reasons
from .applicant import prepare
from .scorecard import Scorecard


@lru_cache(maxsize=1)
def _card() -> Scorecard:
    return Scorecard.load()


def decide_application(payload: dict, card: Scorecard | None = None, rates: dict | None = None) -> dict:
    card = card or _card()
    applicant, errors = prepare(payload, rates)
    if errors:
        return {"ok": False, "errors": errors}

    scored = card.score(applicant)
    pol = card.model["policy"]
    outcome = policy.decide(applicant, scored["pd"], pol)
    approve_score = card.offset + card.factor * math.log((1 - pol["approve_pd"]) / pol["approve_pd"])
    why = reasons.reason_codes(scored["contributions"])
    hints = reasons.improvement_hints(scored["contributions"], scored["score"], approve_score)
    return {
        "ok": True,
        "decision": outcome["decision"],
        "score": scored["score"],
        "probability_of_default": round(scored["pd"], 4),
        "approve_score": round(approve_score),
        "rules": outcome["rules"],
        "reasons": why,
        "hints": hints if outcome["decision"] != "approve" else [],
        "explanation": reasons.explain(outcome["decision"], why, hints),
        "points": [{k: c[k] for k in ("feature", "label", "bin", "points", "best_points")}
                   for c in scored["contributions"]],
        "applicant_gbp": {k: applicant[k] for k in ("annual_income", "loan_amount", "term_months",
                                                     "repayment_to_income")},
        "currency": applicant["currency"],
        "model_version": card.model["version"],
    }
