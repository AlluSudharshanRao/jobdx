"""Turn failing Kubernetes pods into incidents.

Polls the pod list instead of holding a watch open: failures stay visible in pod status, so nothing
is missed while this process restarts, and the API's deduplication absorbs repeats.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from clustermedic.observability.logging import log

WAITING = {
    "CrashLoopBackOff",
    "ImagePullBackOff",
    "ErrImagePull",
    "CreateContainerConfigError",
    "RunContainerError",
}


def incident_from_pod(pod: dict[str, Any]) -> dict[str, Any] | None:
    """The incident for a failing pod, or None for a healthy one."""
    meta, status = pod["metadata"], pod.get("status", {})
    problem, restarts = None, 0
    if status.get("phase") == "Failed" and status.get("reason"):
        problem = status["reason"]  # for example Evicted
    for container in status.get("containerStatuses", []):
        restarts += container.get("restartCount", 0)
        state = container.get("state", {})
        ended = state.get("terminated") or container.get("lastState", {}).get("terminated") or {}
        if (reason := state.get("waiting", {}).get("reason")) in WAITING:
            problem = problem or reason
        if state.get("terminated") and ended.get("exitCode"):
            problem = problem or f"{ended.get('reason', 'Error')} exit code {ended['exitCode']}"
    if problem is None:
        return None
    labels = meta.get("labels", {})
    body = {
        "source": "k8s",
        # The label wins because metrics and logs are keyed by the job, not by the pod.
        "external_ref": labels.get("clustermedic/job-id") or meta["name"],
        "title": f"Pod {meta['name']}: {problem}"[:500],
        "node": pod.get("spec", {}).get("nodeName"),
        "namespace": meta["namespace"],
        "pod": meta["name"],
        # One incident per pod and kind of problem, however often the container restarts.
        "dedupe_hint": f"{meta.get('uid', '')}:{problem}"[:200],
    }
    return {k: v for k, v in body.items() if v}


async def poll_once(k8s: httpx.AsyncClient, api: httpx.AsyncClient, k8s_url: str, selector: str) -> int:
    """Returns how many new incidents were created."""
    params = {"labelSelector": selector} if selector else {}
    reply = await k8s.get(f"{k8s_url}/api/v1/pods", params=params)
    reply.raise_for_status()
    created = 0
    for pod in reply.json()["items"]:
        body = incident_from_pod(pod)
        if body is None:
            continue
        sent = await api.post("/v1/incidents", json=body)
        if sent.status_code == 429:
            return created  # the queue is full; the pods are still there on the next poll
        sent.raise_for_status()
        created += not sent.json()["duplicate"]
    return created


async def watch(
    k8s: httpx.AsyncClient,
    api: httpx.AsyncClient,
    k8s_url: str,
    selector: str,
    interval_s: float,
    stop: asyncio.Event,
) -> None:
    while not stop.is_set():
        try:
            if created := await poll_once(k8s, api, k8s_url, selector):
                log.info("k8s_incidents", created=created)
        except httpx.HTTPError as exc:
            log.warning("k8s_poll_failed", error=type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), interval_s)
        except TimeoutError:
            continue
