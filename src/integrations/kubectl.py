"""Kubernetes integration for relay pod operations."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass


@dataclass
class PodStatus:
    name: str
    namespace: str
    phase: str
    ready: bool
    restarts: int
    raw: dict


@dataclass
class _KubectlResult:
    returncode: int
    stdout: str
    stderr: str


def _run_kubectl(args: list[str]) -> _KubectlResult:
    try:
        result = subprocess.run(
            ["kubectl", *args],
            capture_output=True,
            text=True,
            check=False,
        )
        return _KubectlResult(result.returncode, result.stdout, result.stderr)
    except FileNotFoundError:
        return _KubectlResult(
            127,
            "",
            "kubectl not found — install kubectl and configure cluster access",
        )


def get_pod_status(namespace: str, pod_name: str) -> PodStatus:
    """Return pod status via kubectl. Raises on missing pod or kubectl error."""
    result = _run_kubectl(["get", "pod", pod_name, "-n", namespace, "-o", "json"])
    if result.returncode != 0:
        raise RuntimeError(f"kubectl failed: {result.stderr.strip()}")

    data = json.loads(result.stdout)
    status = data.get("status", {})
    conditions = {c["type"]: c["status"] for c in status.get("conditions", [])}
    container_statuses = status.get("containerStatuses", [])
    ready = all(c.get("ready") for c in container_statuses) if container_statuses else False
    restarts = sum(c.get("restartCount", 0) for c in container_statuses)

    return PodStatus(
        name=data["metadata"]["name"],
        namespace=data["metadata"]["namespace"],
        phase=status.get("phase", "Unknown"),
        ready=ready and conditions.get("Ready") == "True",
        restarts=restarts,
        raw=data,
    )


def delete_pod(namespace: str, pod_name: str, dry_run: bool = True) -> str:
    """Delete a relay pod to trigger restart. Returns kubectl output."""
    args = ["delete", "pod", pod_name, "-n", namespace]
    if dry_run:
        args.append("--dry-run=client")

    result = _run_kubectl(args)
    if result.returncode != 0:
        raise RuntimeError(f"kubectl delete failed: {result.stderr.strip()}")
    return result.stdout.strip()
