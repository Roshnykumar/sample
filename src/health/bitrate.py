"""Bitrate health checks (stub — wire to your monitoring API)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class BitrateHealth:
    side: str
    bitrate_mbps: float | None
    ok: bool
    source: str
    error: str | None = None


def check_bitrate(ingest_id: str, side: str) -> BitrateHealth:
    """
  Return bitrate status for a side.

  TODO: Implement after discovery — options:
    - Prometheus query
    - Internal metrics API
    - Grafana API
  """
    api_url = os.getenv("BITRATE_API_URL")
    if not api_url:
        return BitrateHealth(
            side=side,
            bitrate_mbps=None,
            ok=False,
            source="stub",
            error="BITRATE_API_URL not configured — see docs/discovery-checklist.md",
        )

  # Placeholder for real implementation
    return BitrateHealth(
        side=side,
        bitrate_mbps=None,
        ok=False,
        source="api",
        error="Bitrate API integration not implemented yet",
    )
