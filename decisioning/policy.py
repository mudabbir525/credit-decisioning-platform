"""Lending policy: the score sets the default decision, hard rules can override it."""
from __future__ import annotations


def decide(applicant: dict, pd: float, policy: dict) -> dict:
    triggered: list[str] = []
    decision = "approve"
    if pd > policy["decline_pd"]:
        decision = "decline"
        triggered.append(f"Probability of default {pd:.1%} is above the decline limit of {policy['decline_pd']:.0%}")
    elif pd > policy["approve_pd"]:
        decision = "refer"
        triggered.append(f"Probability of default {pd:.1%} is between the approve and decline limits")

    # hard rules, checked after the score, can only make the outcome stricter
    if applicant["repayment_to_income"] > policy["max_repayment_to_income"]:
        decision = "decline"
        triggered.append(f"Repayments are {applicant['repayment_to_income']:.0%} of income, "
                         f"above the {policy['max_repayment_to_income']:.0%} affordability limit")
    if applicant["annual_income"] < policy["min_income"]:
        decision = "decline"
        triggered.append(f"Income is below the minimum of £{policy['min_income']:,.0f}")
    if applicant["loan_amount"] > policy["max_loan"] and decision == "approve":
        decision = "refer"
        triggered.append(f"Loan is above £{policy['max_loan']:,.0f}, so a person must review it")
    if applicant["missed_payments_12m"] >= policy["refer_missed_payments"] and decision == "approve":
        decision = "refer"
        triggered.append(f"{applicant['missed_payments_12m']} missed payments needs a manual check")
    return {"decision": decision, "rules": triggered}
