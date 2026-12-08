"""Points-based scorecard: look up each answer in a table of bins, add the points, convert to a risk.

Pure Python on purpose. The trained model is just a JSON table of points, so anyone can read it,
and the live function needs no machine-learning libraries.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

MODEL_PATH = Path(__file__).with_name("model.json")


def load_model(path: Path | str = MODEL_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def find_bin(feature: dict, value):
    """Return the bin of `feature` that `value` falls into (missing values have their own bin)."""
    bins = feature["bins"]
    if value is None or (isinstance(value, float) and math.isnan(value)):
        for b in bins:
            if b.get("missing"):
                return b
        raise ValueError(f"{feature['name']} is required")
    if feature["type"] == "categorical":
        for b in bins:
            if b.get("value") == value:
                return b
        raise ValueError(f"{feature['name']}: unknown value {value!r}")
    for b in bins:
        if b.get("missing"):
            continue
        lo, hi = b["lower"], b["upper"]
        if (lo is None or value >= lo) and (hi is None or value < hi):
            return b
    raise ValueError(f"{feature['name']}: {value!r} fits no bin")


class Scorecard:
    def __init__(self, model: dict):
        self.model = model
        self.features = model["features"]
        s = model["scaling"]
        self.factor = s["pdo"] / math.log(2)
        self.offset = s["offset"]

    @classmethod
    def load(cls, path: Path | str = MODEL_PATH) -> "Scorecard":
        return cls(load_model(path))

    def score(self, applicant: dict) -> dict:
        """Score one applicant. Returns the score, probability of default and per-feature points."""
        total = self.model["intercept_points"]
        parts = []
        for f in self.features:
            b = find_bin(f, applicant.get(f["name"]))
            best = max(x["points"] for x in f["bins"])
            parts.append({"feature": f["name"], "label": f["label"], "value": applicant.get(f["name"]),
                          "bin": b["label"], "points": b["points"], "best_points": best})
            total += b["points"]
        score = int(round(total))
        return {"score": score, "pd": self.pd_from_score(total), "contributions": parts}

    def pd_from_score(self, score: float) -> float:
        """Invert the scaling: score -> log-odds of being good -> probability of default."""
        log_odds_good = (score - self.offset) / self.factor
        return 1.0 / (1.0 + math.exp(log_odds_good))
