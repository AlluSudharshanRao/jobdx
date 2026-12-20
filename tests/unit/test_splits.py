from __future__ import annotations

from bench.harness.runner import CASES
from bench.harness.scoring import load_cases


def test_every_case_is_either_studied_or_held_back() -> None:
    study = {c.id for c in load_cases(CASES, "study")}
    held_back = {c.id for c in load_cases(CASES, "held_back")}
    assert not study & held_back
    assert study | held_back == {c.id for c in load_cases(CASES)}
