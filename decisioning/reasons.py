"""Plain-English reasons: why the score is what it is, and what could raise it."""
from __future__ import annotations

REASON_TEXT = {
    "credit_score": "Credit score is lower than most approved applicants",
    "credit_utilisation": "A high share of existing credit limits is in use",
    "missed_payments_12m": "Payments were missed in the last 12 months",
    "repayment_to_income": "The repayments would take a large share of income",
    "employment_years": "Time in current employment is short",
    "home_ownership": "Housing situation scores lower (renting)",
}

IMPROVE_TEXT = {
    "credit_score": "improving your credit score",
    "credit_utilisation": "using less of your existing credit limits",
    "missed_payments_12m": "going 12 months without a missed payment",
    "repayment_to_income": "asking for a smaller loan or a longer term",
    "employment_years": "longer time in your current job",
    "home_ownership": "owning or having a mortgage on your home",
}


def reason_codes(contributions: list[dict], top: int = 3) -> list[dict]:
    """The features where the applicant lost the most points against the best bin."""
    lost = [dict(c, points_lost=round(c["best_points"] - c["points"], 1)) for c in contributions]
    lost = [c for c in lost if c["points_lost"] >= 1]
    lost.sort(key=lambda c: c["points_lost"], reverse=True)
    return [{"feature": c["feature"], "text": REASON_TEXT.get(c["feature"], c["label"]),
             "your_answer": c["bin"], "points_lost": c["points_lost"]} for c in lost[:top]]


def improvement_hints(contributions: list[dict], score: int, approve_score: float, top: int = 3) -> list[dict]:
    """What the score would be if one answer moved to its best band, and whether that would be enough."""
    hints = []
    for c in contributions:
        gain = round(c["best_points"] - c["points"], 1)
        if gain < 1:
            continue
        new_score = score + gain
        hints.append({"feature": c["feature"], "action": IMPROVE_TEXT.get(c["feature"], c["label"]),
                      "points_gain": gain, "would_approve": new_score >= approve_score})
    hints.sort(key=lambda h: h["points_gain"], reverse=True)
    return hints[:top]


def explain(decision: str, reasons: list[dict], hints: list[dict]) -> str:
    if decision == "approve":
        return "Approved. The score is above the approval line and no rule blocked the application."
    head = ("Referred to a person for review. " if decision == "refer"
            else "Declined. ")
    if reasons:
        head += "The main factors were: " + "; ".join(r["text"].lower() for r in reasons) + ". "
    flips = [h for h in hints if h["would_approve"]]
    if flips:
        head += f"Changing one thing, {flips[0]['action']}, could be enough to be approved."
    return head.strip()
