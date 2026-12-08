import json

from training import train


def test_training_run_writes_a_usable_model(tmp_path):
    out = train.main(n=6000, seed=3, batch=1500, out_dir=tmp_path)
    saved = json.loads((tmp_path / "model.json").read_text())
    assert saved["metrics"]["gini"] > 0.4
    assert len(out["monitoring"]["months"]) == 12
    # every feature's points should move the right way: better answers earn more points
    credit = next(f for f in saved["features"] if f["name"] == "credit_score")
    pts = [b["points"] for b in credit["bins"] if not b.get("missing")]
    assert pts == sorted(pts)
