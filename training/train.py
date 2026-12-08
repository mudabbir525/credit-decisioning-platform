"""Train the scorecard, check it, choose the lending policy and build the monitoring history.

Run:  python -m training.train
Writes decisioning/model.json and public data files used by the web page.
Protected characteristics (age) are generated in the data but deliberately kept out of the model.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from decisioning import monitoring
from decisioning.scorecard import Scorecard, find_bin
from training.data import make_loans

ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    ("credit_score", "Credit score", "numeric"),
    ("credit_utilisation", "Share of credit limits used", "numeric"),
    ("missed_payments_12m", "Missed payments, last 12 months", "numeric"),
    ("repayment_to_income", "Repayments as a share of income", "numeric"),
    ("employment_years", "Years in current job", "numeric"),
    ("home_ownership", "Home", "categorical"),
]
FIXED_EDGES = {"missed_payments_12m": [1, 2, 3]}
SCALING = {"base_score": 600, "base_odds": 50, "pdo": 20}
POLICY = {"approve_pd": 0.07, "decline_pd": 0.20, "max_repayment_to_income": 0.45,
          "min_income": 9000, "max_loan": 40000, "refer_missed_payments": 4}


def _fmt(x: float, name: str) -> str:
    if name == "credit_utilisation":
        return f"{x:.0%}"
    if name == "repayment_to_income":
        return f"{x:.0%}"
    return f"{x:g}"


def _label(name, lo, hi):
    if name == "missed_payments_12m":
        if hi is None:
            return f"{int(lo)} or more"
        return str(int(lo)) if lo is not None and hi - lo == 1 else f"{int(hi) - 1}"
    if lo is None:
        return f"under {_fmt(hi, name)}"
    if hi is None:
        return f"{_fmt(lo, name)} or more"
    return f"{_fmt(lo, name)} to under {_fmt(hi, name)}"


def build_bins(train: pd.DataFrame) -> list[dict]:
    feats = []
    for name, label, kind in FEATURES:
        bins = []
        if kind == "categorical":
            for v in ("rent", "mortgage", "own"):
                bins.append({"label": v, "value": v})
        else:
            x = train[name].dropna()
            edges = FIXED_EDGES.get(name) or sorted(set(np.quantile(x, [0.2, 0.4, 0.6, 0.8]).round(3).tolist()))
            bounds = [None] + edges + [None]
            for lo, hi in zip(bounds[:-1], bounds[1:]):
                bins.append({"label": _label(name, lo, hi), "lower": lo, "upper": hi})
            if train[name].isna().any():
                bins.append({"label": "Missing", "missing": True})
        feats.append({"name": name, "label": label, "type": kind, "bins": bins})
    return feats


def assign(feats: list[dict], df: pd.DataFrame) -> pd.DataFrame:
    """Index of the bin each row falls in, per feature."""
    out = {}
    for f in feats:
        idx = {id(b): i for i, b in enumerate(f["bins"])}
        out[f["name"]] = [idx[id(find_bin(f, None if pd.isna(v) else v))] for v in df[f["name"]]]
    return pd.DataFrame(out, index=df.index)


def fit_scorecard(train: pd.DataFrame) -> tuple[dict, list[dict]]:
    feats = build_bins(train)
    idx = assign(feats, train)
    y = train["default"].to_numpy()
    X = np.zeros((len(train), len(feats)))
    iv_by_feature = {}
    for j, f in enumerate(feats):
        nb = len(f["bins"])
        bad = np.bincount(idx[f["name"]], weights=y, minlength=nb)
        tot = np.bincount(idx[f["name"]], minlength=nb).astype(float)
        good = tot - bad
        eps = 0.5
        dg = (good + eps) / (good.sum() + eps * nb)
        db = (bad + eps) / (bad.sum() + eps * nb)
        woe = np.log(dg / db)
        iv_by_feature[f["name"]] = float(((dg - db) * woe).sum())
        for k, b in enumerate(f["bins"]):
            b["woe"] = round(float(woe[k]), 4)
            b["share"] = round(float(tot[k] / tot.sum()), 4)
            b["bad_rate"] = round(float(bad[k] / tot[k]) if tot[k] else 0.0, 4)
        X[:, j] = woe[idx[f["name"]]]
    lr = LogisticRegression(C=1.0, max_iter=1000).fit(X, y)
    factor = SCALING["pdo"] / math.log(2)
    offset = SCALING["base_score"] - factor * math.log(SCALING["base_odds"])
    for j, f in enumerate(feats):
        coef = float(lr.coef_[0][j])
        f["information_value"] = round(iv_by_feature[f["name"]], 3)
        for b in f["bins"]:
            b["points"] = round(factor * -coef * b["woe"], 1)
    model = {"version": "1.0", "scaling": {**SCALING, "offset": offset},
             "intercept_points": offset + factor * -float(lr.intercept_[0]),
             "features": feats, "policy": dict(POLICY)}
    return model, feats


def score_frame(card: Scorecard, df: pd.DataFrame) -> np.ndarray:
    rows = df[[f["name"] for f in card.features]].to_dict("records")
    return np.array([card.score({k: (None if pd.isna(v) else v) for k, v in r.items()})["score"] for r in rows])


def policy_outcomes(card: Scorecard, df: pd.DataFrame, scores: np.ndarray) -> dict:
    pol = card.model["policy"]
    pds = np.array([card.pd_from_score(s) for s in scores])
    dec = np.where(pds > pol["decline_pd"], "decline", np.where(pds > pol["approve_pd"], "refer", "approve"))
    dec = np.where(df["repayment_to_income"].to_numpy() > pol["max_repayment_to_income"], "decline", dec)
    approved = dec == "approve"
    return {"approve_rate": float(approved.mean()), "refer_rate": float((dec == "refer").mean()),
            "decline_rate": float((dec == "decline").mean()),
            "default_rate_approved": float(df["default"].to_numpy()[approved].mean()) if approved.any() else 0.0,
            "default_rate_all": float(df["default"].mean())}


def baseline(card: Scorecard, train: pd.DataFrame, train_scores: np.ndarray) -> dict:
    """What the training population looked like: share per bin, and per score band."""
    feats = {}
    for f in card.features:
        counts = [0] * len(f["bins"])
        ids = {id(b): i for i, b in enumerate(f["bins"])}
        for v in train[f["name"]]:
            counts[ids[id(find_bin(f, None if pd.isna(v) else v))]] += 1
        feats[f["name"]] = monitoring.proportions(counts)
    edges = [float(e) for e in np.quantile(train_scores, np.linspace(0.1, 0.9, 9))]
    counts = np.bincount(np.searchsorted(edges, train_scores, side="right"), minlength=10).tolist()
    return {"features": feats, "score_edges": edges, "score_bands": monitoring.proportions(counts)}


def monitor_batch(card: Scorecard, base: dict, df: pd.DataFrame) -> dict:
    scores = score_frame(card, df)
    good = (1 - df["default"]).to_numpy()
    sb = monitoring.proportions(np.bincount(np.searchsorted(base["score_edges"], scores, side="right"),
                                            minlength=10).tolist())
    feat_psi = {}
    for f in card.features:
        counts = [0] * len(f["bins"])
        ids = {id(b): i for i, b in enumerate(f["bins"])}
        for v in df[f["name"]]:
            counts[ids[id(find_bin(f, None if pd.isna(v) else v))]] += 1
        feat_psi[f["name"]] = round(monitoring.psi(base["features"][f["name"]], monitoring.proportions(counts)), 4)
    p_score = monitoring.psi(base["score_bands"], sb)
    out = policy_outcomes(card, df, scores)
    pred = float(np.mean([card.pd_from_score(s) for s in scores]))
    worst = max([p_score] + list(feat_psi.values()))
    return {"psi_score": round(p_score, 4), "feature_psi": feat_psi,
            "gini": round(monitoring.gini(scores.tolist(), good.tolist()), 4),
            "ks": round(monitoring.ks(scores.tolist(), good.tolist()), 4),
            "approval_rate": round(out["approve_rate"], 4), "predicted_pd": round(pred, 4),
            "actual_default_rate": round(float(df["default"].mean()), 4),
            "mean_score": round(float(scores.mean()), 1), "status": monitoring.psi_status(worst)}


def main(n: int = 40000, seed: int = 11, batch: int = 8000, out_dir: Path = ROOT / "decisioning") -> dict:
    df = make_loans(n, seed)
    train, test = train_test_split(df, test_size=0.25, stratify=df["default"], random_state=1)
    model, feats = fit_scorecard(train)
    card = Scorecard(model)

    s_tr, s_te = score_frame(card, train), score_frame(card, test)
    good_te = (1 - test["default"]).to_numpy().tolist()
    metrics = {"gini": round(monitoring.gini(s_te.tolist(), good_te), 3),
               "ks": round(monitoring.ks(s_te.tolist(), good_te), 3),
               "auc": round(monitoring.auc(s_te.tolist(), good_te), 3),
               "train_rows": int(len(train)), "test_rows": int(len(test)),
               "default_rate": round(float(df["default"].mean()), 4)}
    # challenger: does a more complex model beat the scorecard enough to justify losing transparency?
    cols = [f["name"] for f in feats if f["type"] == "numeric"]
    gb = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.06, max_iter=250, random_state=0)
    gb.fit(train[cols], train["default"])
    gb_good = (1 - gb.predict_proba(test[cols])[:, 1]).tolist()
    metrics["challenger_gini"] = round(monitoring.gini(gb_good, good_te), 3)
    out_pol = policy_outcomes(card, test, s_te)
    metrics["policy"] = {k: round(v, 4) for k, v in out_pol.items()}

    # calibration: predicted vs actual default rate by score decile
    pdv = np.array([card.pd_from_score(s) for s in s_te])
    dec = pd.qcut(pd.Series(pdv).rank(method="first"), 10, labels=False)
    metrics["calibration"] = [{"decile": int(d) + 1, "predicted": round(float(pdv[dec == d].mean()), 4),
                               "actual": round(float(test["default"].to_numpy()[dec == d].mean()), 4)}
                              for d in range(10)]
    model["metrics"] = metrics

    base = baseline(card, train, s_tr)
    months = []
    for m in range(1, 13):
        stress = max(0.0, (m - 5) / 7)
        b = monitor_batch(card, base, make_loans(batch, 1000 + m, stress))
        months.append({"month": m, "stress": round(stress, 2), **b})
    mon = {"note": "Synthetic monthly batches. Months 1-5 match training; from month 6 a simulated downturn builds.",
           "thresholds": {"psi_watch": monitoring.PSI_WATCH, "psi_alert": monitoring.PSI_ALERT,
                          "gini_floor": round(metrics["gini"] - 0.06, 3)},
           "baseline_gini": metrics["gini"], "months": months}

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "model.json").write_text(json.dumps(model, indent=1), encoding="utf-8")
    (out_dir / "monitoring.json").write_text(json.dumps(mon, indent=1), encoding="utf-8")
    return {"model": model, "monitoring": mon}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40000)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    r = main(a.n, a.seed)
    m = r["model"]["metrics"]
    print({k: m[k] for k in ("gini", "ks", "auc", "challenger_gini", "policy")})
    for row in r["monitoring"]["months"]:
        print(row["month"], row["psi_score"], row["gini"], row["approval_rate"], row["status"])
