import json

from pelicanbench.judge_calibration import evaluate_judge_panel


def test_fixture_panel_passes_but_remains_synthetic(root):
    rows = [
        json.loads(line)
        for line in (root / "benchmark/fixtures/design/judge-calibration-observations.jsonl")
        .read_text()
        .splitlines()
    ]
    policy = json.loads((root / "benchmark/judges/calibration-policy.json").read_text())
    report = evaluate_judge_panel(rows, policy, require_empirical=True)
    assert report["panel_technically_qualified"]
    assert report["panel_empirical_threshold_met"]
    assert not report["panel_qualified"]
    assert not report["panel_empirically_qualified"]
    assert report["evidence_level"] == "E2"
    assert report["evidence_context"] == "synthetic-fixture"
    assert not report["empirical_release_claim_permitted"]
