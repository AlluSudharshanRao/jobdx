from __future__ import annotations

from typing import Any

import httpx

from clustermedic.api.k8s_watch import incident_from_pod, poll_once
from clustermedic.schemas import IncidentIn


def pod(name: str, phase: str = "Running", reason: str = "", **container: Any) -> dict[str, Any]:
    status: dict[str, Any] = {"phase": phase, "containerStatuses": [container] if container else []}
    if reason:
        status["reason"] = reason
    meta = {"name": name, "namespace": "ml", "uid": f"uid-{name}", "labels": {}}
    return {"metadata": meta, "spec": {"nodeName": "gn1"}, "status": status}


CRASHING = pod("a", restartCount=4, state={"waiting": {"reason": "CrashLoopBackOff"}})
FAILED = pod("b", "Failed", state={"terminated": {"exitCode": 137, "reason": "OOMKilled"}})
HEALTHY = pod("c", restartCount=1, state={"running": {}}, lastState={"terminated": {"exitCode": 1}})
FINISHED = pod("d", "Succeeded", state={"terminated": {"exitCode": 0, "reason": "Completed"}})


def test_only_failing_pods_become_incidents() -> None:
    bodies = [incident_from_pod(p) for p in (CRASHING, FAILED, HEALTHY, FINISHED, pod("e", "Failed", "Evicted"))]
    titles = [b["title"] if b else None for b in bodies]
    assert titles == ["Pod a: CrashLoopBackOff", "Pod b: OOMKilled exit code 137", None, None, "Pod e: Evicted"]
    assert all(IncidentIn.model_validate(b) for b in bodies if b)


def test_restarts_of_the_same_failure_are_one_incident() -> None:
    later = pod("a", restartCount=9, state={"waiting": {"reason": "CrashLoopBackOff"}})
    first, second = incident_from_pod(CRASHING), incident_from_pod(later)
    assert IncidentIn.model_validate(first).fingerprint() == IncidentIn.model_validate(second).fingerprint()


async def test_poll_submits_each_failing_pod_and_respects_backpressure() -> None:
    sent: list[str] = []

    def api(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        return httpx.Response(202, json={"duplicate": len(sent) == 2}) if len(sent) < 3 else httpx.Response(429)

    cluster = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"items": [CRASHING, HEALTHY, FAILED]}))
    )
    service = httpx.AsyncClient(transport=httpx.MockTransport(api), base_url="http://api")
    assert await poll_once(cluster, service, "http://k8s", "app=vllm") == 1
    assert await poll_once(cluster, service, "http://k8s", "") == 0
    assert len(sent) == 3
