"""VIP vs Amagi issue classification (from ticket #295266 RCA pattern)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.health.bitrate import BitrateHealth
from src.health.relay import RelayHealth
from src.health.vip import VipHealth
from src.integrations.logs import LogEvidence


class Classification(str, Enum):
    HEALTHY = "healthy"
    AMAGI_RELAY = "amagi_relay"
    VIP_SOURCE = "vip_source"
    VIP_PATH = "vip_path"
    INCONCLUSIVE = "inconclusive"


@dataclass
class Diagnosis:
    classification: Classification
    summary: str
    recommended_action: str
    confidence: str  # high | medium | low


def classify(
    relay_health: list[RelayHealth],
    bitrate_health: list[BitrateHealth],
    vip_health: VipHealth,
    log_evidence: LogEvidence,
    bitrate_threshold_mbps: float = 0.1,
) -> Diagnosis:
    """Apply decision rules from support ticket RCA."""

    any_relay_unhealthy = any(not r.healthy for r in relay_health)
    all_bitrate_ok = all(
        b.ok and b.bitrate_mbps is not None and b.bitrate_mbps >= bitrate_threshold_mbps
        for b in bitrate_health
        if b.bitrate_mbps is not None
    )
    any_bitrate_data = any(b.bitrate_mbps is not None for b in bitrate_health)
    connection_up = log_evidence.connection_established or log_evidence.device_updated
    endpoints_match = len(log_evidence.endpoints_seen) > 0

    if all_bitrate_ok and any_bitrate_data:
        return Diagnosis(
            classification=Classification.HEALTHY,
            summary="Bitrate is flowing on monitored sides.",
            recommended_action="No restart needed. Report healthy status to customer.",
            confidence="high",
        )

    if any_relay_unhealthy:
        unhealthy = [r.side for r in relay_health if not r.healthy]
        return Diagnosis(
            classification=Classification.AMAGI_RELAY,
            summary=f"Relay pod unhealthy on side(s): {', '.join(unhealthy)}.",
            recommended_action="Restart affected in-relay pod(s), then re-check bitrate after 2 minutes.",
            confidence="high",
        )

    if connection_up and endpoints_match and vip_health.path_active is True:
        if vip_health.source_sending is False or (any_bitrate_data and not all_bitrate_ok):
            return Diagnosis(
                classification=Classification.VIP_SOURCE,
                summary=(
                    "Connection established with correct endpoints but no bitrate. "
                    "Matches ticket #295266 pattern — VIP likely not sending when connection came up."
                ),
                recommended_action="Escalate to VIP team. Do not restart relay again unless instructed.",
                confidence="high",
            )

    if vip_health.path_active is False:
        return Diagnosis(
            classification=Classification.VIP_PATH,
            summary="VIP path is not active.",
            recommended_action="Escalate to VIP team to restore path before restarting relay.",
            confidence="medium",
        )

    if connection_up and not any_bitrate_data:
        return Diagnosis(
            classification=Classification.INCONCLUSIVE,
            summary="Connection logs present but bitrate monitoring not configured.",
            recommended_action="Configure BITRATE_API_URL, re-run diagnose, or check bitrate manually.",
            confidence="low",
        )

    return Diagnosis(
        classification=Classification.INCONCLUSIVE,
        summary="Insufficient data to classify. Complete discovery checklist and wire integrations.",
        recommended_action="Run docs/discovery-checklist.md and implement missing health checks.",
        confidence="low",
    )
