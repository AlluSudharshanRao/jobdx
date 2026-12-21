from __future__ import annotations

from bench.harness.report import summary
from bench.harness.scoring import CaseResult


def result(predicted: str, status: str, expected: str = "disk_full") -> CaseResult:
    return CaseResult(
        case_id="X-01",
        incident_id="i",
        repeat=0,
        expected=expected,
        predicted=predicted,
        top3=[predicted],
        confidence=0.5,
        status=status,
        correct_top1=predicted == expected,
        correct_top3=predicted == expected,
        latency_s=1.0,
        llm_calls=1,
        tool_calls=1,
        tokens_in=1,
        tokens_out=1,
        cost_usd=0.0,
    )


def test_an_answer_of_unknown_hands_the_case_to_a_person() -> None:
    """HolmesGPT has no escalation step. Its unknown must not count as a confident wrong answer."""
    answered = [
        result("unknown", "ANSWERED"),
        result("cuda_oom_batch", "ANSWERED"),
        result("disk_full", "ANSWERED"),
    ]
    assert summary(answered)["confident_wrong"] == 1 / 3
    ours = [result("unknown", "ESCALATED"), result("cuda_oom_batch", "AWAITING_APPROVAL")]
    assert summary(ours)["confident_wrong"] == 1 / 2
