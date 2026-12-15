"""v5.6 finding_key: property-based checks (Hypothesis). Skipped when Hypothesis is not installed.

Found by reading kb_qa_outcomes.finding_key: the old '|'.join let two different findings share a key
(file 'a|b', category 'c' vs file 'a', category 'b|c'). These properties pin the fix down over generated inputs.
"""
import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given, strategies as st  # noqa: E402

import kb_qa_outcomes as o  # noqa: E402

text = st.text(max_size=40)  # includes '|', whitespace, unicode
finding = st.fixed_dictionaries({"file": text, "category": text, "summary": text})


def norm(s):
    return " ".join(s.casefold().split())


@given(finding, finding)
def test_different_normalised_fields_never_share_a_key(a, b):
    same_fields = all(norm(a[k]) == norm(b[k]) for k in ("file", "category", "summary"))
    if not same_fields:
        assert o.finding_key(a) != o.finding_key(b)


@given(finding)
def test_key_ignores_case_and_whitespace_rewording(f):
    reworded = {k: " ".join(v.upper().split()).replace(" ", "   ") for k, v in f.items()}
    assert o.finding_key(f) == o.finding_key(reworded)


@given(st.text(max_size=20), st.text(max_size=20))
def test_pipe_in_fields_cannot_collide(x, y):
    a = {"file": x + "|" + y, "category": "c", "summary": "s"}
    b = {"file": x, "category": y + "|c", "summary": "s"}
    if norm(a["file"]) != norm(b["file"]) or norm(b["category"]) != norm(a["category"]):
        assert o.finding_key(a) != o.finding_key(b)


@given(st.one_of(st.none(), st.text(), st.integers(), st.dictionaries(st.text(max_size=5), st.text(max_size=5))))
def test_never_raises_on_any_input(value):
    key = o.finding_key(value)
    assert key is None or isinstance(key, str)


@given(finding)
def test_key_is_a_string_for_a_finding_dict(f):
    key = o.finding_key(f)
    assert isinstance(key, str) and key.startswith("[")
