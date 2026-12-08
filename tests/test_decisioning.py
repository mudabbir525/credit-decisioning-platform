import json
import math
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from decisioning import fx, monitoring
from decisioning.applicant import prepare
from decisioning.engine import decide_application
from decisioning.policy import decide
from decisioning.scorecard import Scorecard, find_bin

GOOD = dict(currency="GBP", annual_income=42000, loan_amount=9000, term_months=36, credit_score=720,
            credit_utilisation=0.2, missed_payments_12m=0, employment_years=6, home_ownership="mortgage")
BAD = dict(GOOD, credit_score=540, credit_utilisation=0.8, missed_payments_12m=3,
           home_ownership="rent", employment_years=0.5)


@pytest.fixture(scope="module")
def card():
    return Scorecard.load()


# ---- scorecard -------------------------------------------------------------------------------

def test_better_answers_never_score_lower(card):
    low = card.score(prepare(BAD)[0])["score"]
    high = card.score(prepare(GOOD)[0])["score"]
    assert high > low + 80


def test_score_and_pd_are_consistent(card):
    pd_600 = card.pd_from_score(600)
    assert pd_600 == pytest.approx(1 / 51, rel=1e-6)          # 600 points = 50:1 odds
    assert card.pd_from_score(620) == pytest.approx(1 / 101, rel=1e-6)   # +20 points doubles the odds


def test_missing_optional_answer_uses_the_missing_bin(card):
    f = next(f for f in card.features if f["name"] == "employment_years")
    assert find_bin(f, None)["label"] == "Missing"


def test_missing_required_answer_is_rejected(card):
    f = next(f for f in card.features if f["name"] == "credit_score")
    with pytest.raises(ValueError):
        find_bin(f, None)


# ---- validation and currency -----------------------------------------------------------------

def test_validation_lists_every_problem():
    _, errors = prepare({"currency": "ZZZ", "credit_score": 900})
    assert any("currency" in e for e in errors)
    assert any("credit_score" in e for e in errors)
    assert any("annual_income is required" in e for e in errors)


def test_booleans_are_not_numbers():
    _, errors = prepare(dict(GOOD, term_months=True))
    assert any("term_months" in e for e in errors)


def test_inr_application_matches_the_same_application_in_pounds():
    rate = fx.load_rates()["rates"]["INR"]
    inr = dict(GOOD, currency="INR", annual_income=GOOD["annual_income"] * rate, loan_amount=GOOD["loan_amount"] * rate)
    a, b = decide_application(GOOD), decide_application(inr)
    assert a["score"] == b["score"] and a["decision"] == b["decision"]


def test_repayment_to_income_is_annualised():
    a, _ = prepare(dict(GOOD, loan_amount=12000, term_months=24, annual_income=30000))
    assert a["repayment_to_income"] == pytest.approx(12000 / 24 * 12 / 30000, abs=1e-4)


# ---- policy ----------------------------------------------------------------------------------

POLICY = {"approve_pd": 0.07, "decline_pd": 0.2, "max_repayment_to_income": 0.45, "min_income": 9000,
          "max_loan": 40000, "refer_missed_payments": 4}
BASE = {"repayment_to_income": 0.2, "annual_income": 30000, "loan_amount": 6000, "missed_payments_12m": 0}


def test_policy_bands():
    assert decide(BASE, 0.03, POLICY)["decision"] == "approve"
    assert decide(BASE, 0.10, POLICY)["decision"] == "refer"
    assert decide(BASE, 0.30, POLICY)["decision"] == "decline"


def test_affordability_rule_overrides_a_good_score():
    out = decide(dict(BASE, repayment_to_income=0.6), 0.01, POLICY)
    assert out["decision"] == "decline" and out["rules"]


def test_hard_rules_never_make_a_decline_softer():
    out = decide(dict(BASE, loan_amount=50000), 0.30, POLICY)
    assert out["decision"] == "decline"


def test_large_loan_goes_to_a_person():
    assert decide(dict(BASE, loan_amount=50000), 0.01, POLICY)["decision"] == "refer"


# ---- end to end and explanations --------------------------------------------------------------

def test_good_applicant_is_approved_with_no_hints():
    r = decide_application(GOOD)
    assert r["ok"] and r["decision"] == "approve" and r["hints"] == []


def test_bad_applicant_is_declined_with_ordered_reasons():
    r = decide_application(BAD)
    assert r["decision"] == "decline"
    lost = [x["points_lost"] for x in r["reasons"]]
    assert 1 <= len(lost) <= 3 and lost == sorted(lost, reverse=True)
    assert "Declined" in r["explanation"]


def test_hints_say_when_one_change_would_be_enough():
    borderline = dict(GOOD, credit_score=610, credit_utilisation=0.6, missed_payments_12m=1, home_ownership="rent")
    r = decide_application(borderline)
    assert r["decision"] in ("refer", "decline")
    assert r["hints"] and all(h["points_gain"] >= 1 for h in r["hints"])


def test_invalid_input_returns_errors_not_exceptions():
    r = decide_application({"annual_income": -5})
    assert r["ok"] is False and r["errors"]


# ---- monitoring maths ------------------------------------------------------------------------

def test_psi_is_zero_for_identical_distributions():
    d = [0.1, 0.2, 0.3, 0.4]
    assert monitoring.psi(d, d) == pytest.approx(0.0)


def test_psi_matches_a_hand_calculation():
    expected, actual = [0.5, 0.5], [0.4, 0.6]
    by_hand = (0.4 - 0.5) * math.log(0.4 / 0.5) + (0.6 - 0.5) * math.log(0.6 / 0.5)
    assert monitoring.psi(expected, actual) == pytest.approx(by_hand)


def test_psi_status_thresholds():
    assert monitoring.psi_status(0.05) == "stable"
    assert monitoring.psi_status(0.15) == "watch"
    assert monitoring.psi_status(0.30) == "alert"


def test_gini_of_a_perfect_and_a_random_model():
    assert monitoring.gini([1, 2, 3, 4], [0, 0, 1, 1]) == pytest.approx(1.0)
    assert monitoring.gini([1, 1, 1, 1], [0, 1, 0, 1]) == pytest.approx(0.0)


def test_ks_of_a_perfect_model_is_one():
    assert monitoring.ks([1, 2, 3, 4], [0, 0, 1, 1]) == pytest.approx(1.0)


def test_saved_monitoring_shows_the_simulated_downturn():
    data = json.load(open("decisioning/monitoring.json"))
    months = data["months"]
    assert months[0]["status"] == "stable" and months[-1]["status"] == "alert"
    assert months[-1]["psi_score"] > months[0]["psi_score"] * 10


def test_saved_model_is_accurate_enough_and_beats_nothing_it_should_not():
    m = json.load(open("decisioning/model.json"))["metrics"]
    assert m["gini"] > 0.5 and m["ks"] > 0.35
    assert m["challenger_gini"] - m["gini"] < 0.05      # the complex model barely beats the scorecard


# ---- HTTP functions --------------------------------------------------------------------------

@pytest.fixture(scope="module")
def server():
    from scripts.dev_server import Router
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Router)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def post(url, body):
    req = Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urlopen(req) as r:
            return r.status, json.load(r)
    except HTTPError as e:
        return e.code, json.load(e)


def test_decide_endpoint_ok(server):
    status, body = post(server + "/api/decide", GOOD)
    assert status == 200 and body["decision"] == "approve"


def test_decide_endpoint_rejects_bad_input(server):
    status, body = post(server + "/api/decide", {"currency": "GBP"})
    assert status == 400 and body["errors"]


def test_model_and_monitoring_endpoints(server):
    with urlopen(server + "/api/model") as r:
        assert json.load(r)["version"]
    with urlopen(server + "/api/monitoring") as r:
        assert len(json.load(r)["months"]) == 12
