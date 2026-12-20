from __future__ import annotations

from bench.harness.external import pick, without_label


def test_the_line_that_names_the_answer_is_removed() -> None:
    assert without_label("[inject] mode=oom_killer host=a pid=1\nKilled\n") == "Killed\n"


def test_samples_share_no_log() -> None:
    rows = [{"id": i} for i in range(31)]
    samples = [pick(rows, 10, n) for n in (1, 2, 3)]
    assert [len(s) for s in samples] == [10, 10, 10]
    assert len({r["id"] for s in samples for r in s}) == 30
    assert samples[0] == pick(rows, 10, 1), "a sample must be the same in every run"
