"""kb_qa_outcomes.py - Worker outcomes per QA finding and kb-qa rulings on disputes (v5.6 T004).

After a structured kb-qa rejection, the worker answers every blocking finding before the ticket may go
back to verify:  fixed | disputed | wont_fix  (disputed and wont_fix carry a note).
The next kb-qa round sees the disputes first and rules on each:  upheld | withdrawn.
Withdrawn findings are the false-flag signal. A finding disputed again after kb-qa upheld it, or an upheld
dispute about intent (category 'outcome'), goes to kb-qa-arbiter instead of another loop.

Pure functions over a ticket's history (kb_history entries, oldest first). Worker answers are history
entries with event == "finding_outcomes"; rulings ride on the kb-qa verdict entry.
"""
from __future__ import annotations

import json
from typing import Any, Optional

import kb_qa_findings

OUTCOMES = ("fixed", "disputed", "wont_fix")
RULINGS = ("upheld", "withdrawn")
MIN_NOTE = 20
MIN_RULING_NOTE = 10
EVENT = "finding_outcomes"


def _verdict_indexes(hist: list[dict]) -> list[int]:
    return [i for i, e in enumerate(hist) if kb_qa_findings.is_qa_verdict(e)]


def _is_reject(e: dict) -> bool:
    return e.get("verdict") == "reject" or (not e.get("verdict") and str(e.get("to")) in ("build", "blocked"))


def open_blocking(hist: list[dict]) -> list[dict]:
    """Blocking findings of the last kb-qa verdict if it was a structured rejection, else []."""
    idx = _verdict_indexes(hist)
    if not idx:
        return []
    last = hist[idx[-1]]
    if not _is_reject(last):
        return []
    # Hand-written or older history may omit optional fields; blocking() expects validated findings.
    return kb_qa_findings.blocking([dict(f, pre_existing=bool(f.get("pre_existing")))
                                    for f in (last.get("findings") or []) if isinstance(f, dict)])


def outcomes_since_last_verdict(hist: list[dict]) -> dict[str, dict]:
    idx = _verdict_indexes(hist)
    start = idx[-1] + 1 if idx else 0
    merged: dict[str, dict] = {}
    for e in hist[start:]:
        if e.get("event") == EVENT and isinstance(e.get("outcomes"), dict):
            merged.update(e["outcomes"])
    return merged


def missing_outcomes(hist: list[dict]) -> list[str]:
    answered = outcomes_since_last_verdict(hist)
    return [f["id"] for f in open_blocking(hist) if f["id"] not in answered]


def validate_outcomes(raw: Any, open_findings: list[dict]) -> dict[str, dict]:
    """{id: {outcome, note}} -> clean dict with the finding's category and severity attached."""
    if not isinstance(raw, dict) or not raw:
        raise ValueError("finding_outcomes must be an object: {\"F1\": {\"outcome\": \"fixed|disputed|wont_fix\", \"note\": \"...\"}}.")
    by_id = {f["id"]: f for f in open_findings}
    if not by_id:
        raise ValueError("There are no open blocking findings to answer (the last kb-qa verdict was not a structured rejection).")
    clean: dict[str, dict] = {}
    for fid, val in raw.items():
        fid = str(fid).strip()
        if fid not in by_id:
            raise ValueError(f"finding_outcomes.{fid}: not an open blocking finding (open: {', '.join(by_id)}).")
        if isinstance(val, str):
            val = {"outcome": val}
        if not isinstance(val, dict):
            raise ValueError(f"finding_outcomes.{fid} must be {{outcome, note}}.")
        outcome = str(val.get("outcome") or "").strip().lower()
        if outcome not in OUTCOMES:
            raise ValueError(f"finding_outcomes.{fid}.outcome must be one of: {', '.join(OUTCOMES)}.")
        note = str(val.get("note") or "").strip()
        if outcome != "fixed" and len(note) < MIN_NOTE:
            raise ValueError(f"finding_outcomes.{fid}: '{outcome}' needs a note of at least {MIN_NOTE} characters saying why.")
        f = by_id[fid]
        clean[fid] = {"outcome": outcome, "note": note[:1000], "category": f.get("category"), "severity": f.get("severity")}
    return clean


def disputed_since_last_verdict(hist: list[dict]) -> list[dict]:
    """Findings the worker disputed since kb-qa last ruled, with the finding text, for the next round."""
    findings = {f["id"]: f for f in open_blocking(hist)}
    return [{"id": fid, "note": o.get("note", ""), "finding": findings.get(fid)}
            for fid, o in outcomes_since_last_verdict(hist).items() if o.get("outcome") == "disputed"]


def validate_rulings(raw: Any, disputed_ids: list[str]) -> list[dict]:
    """kb-qa must rule on exactly the disputed findings: [{id, ruling: upheld|withdrawn, note}]."""
    if not disputed_ids:
        if raw:
            raise ValueError("rulings given but nothing was disputed since the last verdict.")
        return []
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"The worker disputed {', '.join(disputed_ids)}: pass rulings=[{{id, ruling: upheld|withdrawn, note}}] for each.")
    clean, seen = [], set()
    for i, r in enumerate(raw):
        if not isinstance(r, dict):
            raise ValueError(f"rulings[{i}] must be an object")
        rid = str(r.get("id") or "").strip()
        ruling = str(r.get("ruling") or "").strip().lower()
        note = str(r.get("note") or "").strip()
        if rid not in disputed_ids:
            raise ValueError(f"rulings[{i}].id '{rid}' was not disputed (disputed: {', '.join(disputed_ids)}).")
        if rid in seen:
            raise ValueError(f"rulings[{i}]: '{rid}' ruled twice.")
        if ruling not in RULINGS:
            raise ValueError(f"rulings[{i}].ruling must be upheld or withdrawn.")
        if len(note) < MIN_RULING_NOTE:
            raise ValueError(f"rulings[{i}].note: give the evidence (at least {MIN_RULING_NOTE} characters).")
        seen.add(rid)
        clean.append({"id": rid, "ruling": ruling, "note": note[:1000]})
    missing = [d for d in disputed_ids if d not in seen]
    if missing:
        raise ValueError(f"Rule on every disputed finding: missing {', '.join(missing)}.")
    return clean


def finding_key(f: Optional[dict]) -> Optional[str]:
    """Identity of a finding across rounds: ids like F1 are reused, so match on file, category and summary.

    Fields are JSON-encoded as a list, so a '|' inside a field cannot make two different findings collide
    (the old '|'.join did: file 'a|b' + category 'c' matched file 'a' + category 'b|c'). Case, surrounding
    and internal whitespace are normalised, so cosmetic rewording of the same finding keeps its key."""
    if not isinstance(f, dict):
        return None
    parts = [" ".join(str(f.get(k) or "").casefold().split()) for k in ("file", "category", "summary")]
    return json.dumps(parts, ensure_ascii=True)


def previously_upheld(hist: list[dict], fid: str, key: Optional[str] = None) -> bool:
    """kb-qa upheld a dispute on this finding before. With a key, a reused id for a different finding does not count."""
    for e in hist:
        if not kb_qa_findings.is_qa_verdict(e):
            continue
        for r in e.get("rulings") or []:
            if isinstance(r, dict) and r.get("id") == fid and r.get("ruling") == "upheld":
                if key is None or r.get("key") is None or r.get("key") == key:
                    return True
    return False


def second_disputes(hist: list[dict], outcomes: dict[str, dict]) -> list[str]:
    """Findings disputed again although kb-qa already upheld them: these go to the arbiter."""
    keys = {f["id"]: finding_key(f) for f in open_blocking(hist)}
    return [fid for fid, o in outcomes.items()
            if o.get("outcome") == "disputed" and previously_upheld(hist, fid, keys.get(fid))]


def with_keys(rulings: list[dict], hist: list[dict]) -> list[dict]:
    """Attach the disputed finding's identity to each ruling (stored on the verdict)."""
    keys = {f["id"]: finding_key(f) for f in open_blocking(hist)}
    return [dict(r, key=keys.get(r["id"])) for r in rulings]


def upheld_intent_disputes(rulings: list[dict], findings_by_id: dict[str, dict]) -> list[str]:
    """Upheld disputes about intent drift (category 'outcome'): the worker and kb-qa disagree on what the ticket is for."""
    return [r["id"] for r in rulings if r["ruling"] == "upheld"
            and (findings_by_id.get(r["id"]) or {}).get("category") == "outcome"]


def ticket_stats(hist: list[dict], since_ok=lambda e: True) -> dict[str, list]:
    """Worker outcomes and kb-qa rulings with their categories, for kb_qa_metrics."""
    rulings: list[dict] = []
    latest: dict[tuple, dict] = {}
    cats: dict[str, Optional[str]] = {}
    for e in hist:
        if kb_qa_findings.is_qa_verdict(e):
            for f in e.get("findings") or []:
                if isinstance(f, dict) and f.get("id"):
                    cats[str(f["id"])] = f.get("category")
            if since_ok(e):
                for r in e.get("rulings") or []:
                    if isinstance(r, dict) and r.get("ruling") in RULINGS:
                        rulings.append({"ruling": r["ruling"], "category": cats.get(str(r.get("id"))) or "unknown"})
        elif e.get("event") == EVENT and isinstance(e.get("outcomes"), dict) and since_ok(e):
            for fid, o in e["outcomes"].items():
                if isinstance(o, dict) and o.get("outcome") in OUTCOMES:
                    # One answer per finding per round: a re-answer replaces the earlier one (C215 F4).
                    latest[(e.get("qa_round"), fid)] = {"outcome": o["outcome"],
                                                         "category": o.get("category") or cats.get(fid) or "unknown"}
    outcomes = list(latest.values())
    return {"outcomes": outcomes, "rulings": rulings}
