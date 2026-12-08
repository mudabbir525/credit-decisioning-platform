"""Synthetic loan applications with a known default process, plus a 'stress' setting for drift.

`stress` runs from 0 (the world the model was trained on) to 1 (a downturn): credit scores fall,
people use more of their limits, miss more payments, and a hidden factor the model never sees starts
to matter. That is what the monitoring page is built to catch.
"""
import numpy as np
import pandas as pd


def make_loans(n: int = 40000, seed: int = 11, stress: float = 0.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    age = rng.integers(21, 70, n)
    income = np.exp(rng.normal(10.2, 0.45, n)).round(-2)
    employment_years = np.clip(rng.gamma(2.2, 3.0, n), 0, 40).round(1)
    home = rng.choice(["rent", "mortgage", "own"], n, p=[0.38 + 0.06 * stress, 0.45 - 0.06 * stress, 0.17])
    loan_amount = np.clip(rng.normal(0.35, 0.18, n) * income, 1000, 45000).round(-2)
    term = rng.choice([12, 24, 36, 48, 60], n, p=[0.1, 0.2, 0.35, 0.15, 0.2])
    credit_score = np.clip(rng.normal(640 - 45 * stress, 85, n) + 0.002 * (income - 27000), 300, 850).round()
    utilisation = np.clip(rng.beta(2, 3, n) + 0.12 * stress - 0.0004 * (credit_score - 600), 0, 1.2).round(3)
    missed = rng.poisson(np.clip(0.9 + 0.5 * stress - 0.0012 * (credit_score - 500), 0.05, 2.5))
    dti = (loan_amount / term * 12 / income).round(3)
    hidden = rng.normal(0, 1, n)          # something that matters in a downturn and is not in the model

    logit = (-4.1
             - 0.0095 * (credit_score - 640)
             + 2.2 * utilisation
             + 0.30 * missed
             + 3.0 * dti
             - 0.04 * np.minimum(employment_years, 10)
             + 0.35 * (home == "rent")
             - 0.01 * (age - 40)
             + 0.9 * stress * hidden
             + 0.35 * stress
             + rng.normal(0, 0.25, n))
    default = rng.random(n) < 1 / (1 + np.exp(-logit))
    df = pd.DataFrame(dict(age=age, annual_income=income, employment_years=employment_years,
                           home_ownership=home, loan_amount=loan_amount, term_months=term,
                           credit_score=credit_score, credit_utilisation=utilisation,
                           missed_payments_12m=missed, repayment_to_income=dti,
                           default=default.astype(int)))
    df.loc[rng.random(n) < 0.04, "employment_years"] = np.nan
    df.loc[rng.random(n) < 0.02, "credit_utilisation"] = np.nan
    return df
