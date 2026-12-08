"""Model monitoring maths: population stability index, Gini and KS. Pure Python."""
from __future__ import annotations

import math
from typing import Sequence

PSI_WATCH = 0.10
PSI_ALERT = 0.25


def psi(expected: Sequence[float], actual: Sequence[float], floor: float = 1e-4) -> float:
    """Population stability index between two distributions given as proportions per bin.

    sum((actual - expected) * ln(actual / expected)). Below 0.10 is stable, 0.10 to 0.25 is worth
    watching, above 0.25 means the population has shifted enough to review the model.
    """
    if len(expected) != len(actual):
        raise ValueError("distributions must have the same number of bins")
    total = 0.0
    for e, a in zip(expected, actual):
        e, a = max(e, floor), max(a, floor)
        total += (a - e) * math.log(a / e)
    return total


def proportions(counts: Sequence[int]) -> list[float]:
    n = sum(counts)
    return [c / n for c in counts] if n else [0.0] * len(counts)


def psi_status(value: float) -> str:
    if value < PSI_WATCH:
        return "stable"
    return "watch" if value < PSI_ALERT else "alert"


def auc(scores: Sequence[float], good: Sequence[int]) -> float:
    """Probability a random good customer scores higher than a random bad one (ties count half)."""
    pairs = sorted(zip(scores, good), key=lambda t: t[0])
    n_good = sum(good)
    n_bad = len(good) - n_good
    if n_good == 0 or n_bad == 0:
        raise ValueError("need both good and bad outcomes")
    rank_sum, i = 0.0, 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + j) / 2 + 1
        rank_sum += avg_rank * sum(g for _, g in pairs[i:j + 1])
        i = j + 1
    return (rank_sum - n_good * (n_good + 1) / 2) / (n_good * n_bad)


def gini(scores: Sequence[float], good: Sequence[int]) -> float:
    return 2 * auc(scores, good) - 1


def ks(scores: Sequence[float], good: Sequence[int]) -> float:
    """Largest gap between the cumulative share of goods and of bads as the score rises."""
    pairs = sorted(zip(scores, good), key=lambda t: t[0])
    n_good = sum(good)
    n_bad = len(good) - n_good
    cg = cb = best = 0.0
    for _, g in pairs:
        if g:
            cg += 1 / n_good
        else:
            cb += 1 / n_bad
        best = max(best, abs(cg - cb))
    return best
