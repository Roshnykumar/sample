"""Relay pod health checks."""

from __future__ import annotations

from dataclasses import dataclass

from src.integrations.kubectl import PodStatus, get_pod_status
from src.registry import IngestPoint, SideConfig


@dataclass
class RelayHealth:
    side: str
    pod_name: str
    status: PodStatus | None
    healthy: bool
    error: str | None = None


def check_relay_side(
    ingest: IngestPoint,
    side: str,
    side_config: SideConfig,
) -> RelayHealth:
    pod_name = side_config.relay_pod
    if not pod_name:
        return RelayHealth(
            side=side,
            pod_name="",
            status=None,
            healthy=False,
            error="No relay_pod configured for this side",
        )

    try:
        status = get_pod_status(ingest.namespace, pod_name)
        healthy = status.phase == "Running" and status.ready
        return RelayHealth(side=side, pod_name=pod_name, status=status, healthy=healthy)
    except RuntimeError as exc:
        return RelayHealth(
            side=side,
            pod_name=pod_name,
            status=None,
            healthy=False,
            error=str(exc),
        )
