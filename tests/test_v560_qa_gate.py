"""v5.6 T007: scripts/qa_gate.py compares a kb-qa eval run with the baseline."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import qa_gate  # noqa: E402

SUMMARY = {"recall": 0.8, "located_recall": 0.9, "clean_pass_rate": 0.8, "false_flags_per_clean_case": 0.2,
           "cost_usd_per_case": 0.02, "errors": 0}
IDS = ["B01", "B02", "C01"]


def write(tmp_path, name, summary=None, complete=True, ids=IDS, errored=()):
    cases = [{"id": i, **({"error": "boom"} if i in errored else {})} for i in ids]
    data = {"schema": 1, "complete": complete, "summary": {**SUMMARY, **(summary or {})}, "cases": cases}
    p = tmp_path / name
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def gate(tmp_path, **run):
    base = write(tmp_path, "base.json")
    cur = write(tmp_path, "cur.json", **run)
    return qa_gate.main(["--results", str(cur), "--baseline", str(base)])


def test_same_numbers_pass(tmp_path, capsys):
    assert gate(tmp_path) == 0
    assert "GATE PASS" in capsys.readouterr().out


def test_noise_within_margin_passes(tmp_path):
    assert gate(tmp_path, summary={"recall": 0.7, "false_flags_per_clean_case": 0.4, "cost_usd_per_case": 0.03}) == 0


def test_each_regression_fails(tmp_path, capsys):
    for bad in ({"recall": 0.6}, {"located_recall": 0.7}, {"clean_pass_rate": 0.5},
                {"false_flags_per_clean_case": 0.5}, {"cost_usd_per_case": 0.031}):
        assert gate(tmp_path, summary=bad) == 1, bad
        out = capsys.readouterr().out
        assert "GATE FAIL" in out and next(iter(bad)) in out


def test_better_numbers_pass(tmp_path):
    assert gate(tmp_path, summary={"recall": 1.0, "false_flags_per_clean_case": 0.0, "cost_usd_per_case": 0.01}) == 0


def test_metric_missing_on_one_side_fails(tmp_path):
    assert gate(tmp_path, summary={"recall": None}) == 1


def test_incomplete_or_errored_run_refused(tmp_path, capsys):
    assert gate(tmp_path, complete=False) == 2
    assert "not complete" in capsys.readouterr().err
    assert gate(tmp_path, errored=("B02",)) == 2
    assert "B02" in capsys.readouterr().err


def test_different_case_set_refused(tmp_path, capsys):
    assert gate(tmp_path, ids=["B01", "C01"]) == 2
    assert "B02" in capsys.readouterr().err


def test_missing_or_bad_baseline(tmp_path, capsys):
    cur = write(tmp_path, "cur.json")
    assert qa_gate.main(["--results", str(cur), "--baseline", str(tmp_path / "nope.json")]) == 2
    bad = tmp_path / "bad.json"
    bad.write_text("[1, 2]", encoding="utf-8")
    assert qa_gate.main(["--results", str(cur), "--baseline", str(bad)]) == 2
    assert "not a qa_eval results file" in capsys.readouterr().err
