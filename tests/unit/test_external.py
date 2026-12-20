from __future__ import annotations

from bench.harness.external import pick


def test_the_second_sample_shares_no_log_with_the_first() -> None:
    rows = [{"id": i} for i in range(31)]
    first, second = pick(rows, 10, fresh=False), pick(rows, 10, fresh=True)
    assert len(first) == len(second) == 10
    assert not [r for r in second if r in first]
    assert first == pick(rows, 10, fresh=False), "a sample must be the same in every run"
