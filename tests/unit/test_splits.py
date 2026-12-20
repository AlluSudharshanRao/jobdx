from __future__ import annotations

from bench.harness.runner import CASES
from bench.harness.scoring import load_cases


def test_every_case_is_either_studied_or_held_back() -> None:
    study = {c.id for c in load_cases(CASES, "study")}
    held_back = {c.id for c in load_cases(CASES, "held_back")}
    assert not study & held_back
    assert study | held_back == {c.id for c in load_cases(CASES)}


def test_hard_cases_are_apart_from_the_first_31() -> None:
    hard = load_cases(CASES.with_name("cases_hard"))
    first = load_cases(CASES)
    assert len(hard) == 11 and len(first) == 31
    assert not {c.id for c in hard} & {c.id for c in first}
    assert not {c.incident.external_ref for c in hard} & {c.incident.external_ref for c in first}
    assert all(c.expected_evidence["key"] for c in hard), "every hard case has key evidence"
