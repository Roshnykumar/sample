"""VideoIPath (VIP) health checks (stub — wire to VIP API)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class VipHealth:
    source_id: str
    path_active: bool | None
    source_sending: bool | None
    source: str
    error: str | None = None


def check_vip(vip_source_id: str) -> VipHealth:
    """
  Return VIP path and source status.

  TODO: Implement after discovery with VideoIPath API.
  """
    api_url = os.getenv("VIP_API_URL")
    if not api_url:
        return VipHealth(
            source_id=vip_source_id,
            path_active=None,
            source_sending=None,
            source="stub",
            error="VIP_API_URL not configured — see docs/discovery-checklist.md",
        )

    return VipHealth(
        source_id=vip_source_id,
        path_active=None,
        source_sending=None,
        source="api",
        error="VIP API integration not implemented yet",
    )
