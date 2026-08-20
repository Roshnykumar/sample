"""Tests for VIP vs Amagi classification."""

from src.diagnosis.classifier import Classification, classify
from src.health.bitrate import BitrateHealth
from src.health.relay import RelayHealth
from src.health.vip import VipHealth
from src.integrations.logs import LogEvidence


def _relay(side: str, healthy: bool) -> RelayHealth:
    return RelayHealth(side=side, pod_name=f"pod-{side}", status=None, healthy=healthy)


def test_healthy_when_bitrate_ok():
    diagnosis = classify(
        relay_health=[_relay("X", True)],
        bitrate_health=[BitrateHealth(side="X", bitrate_mbps=5.0, ok=True, source="test")],
        vip_health=VipHealth(source_id="EC-REM690-Y", path_active=True, source_sending=True, source="test"),
        log_evidence=LogEvidence(connection_established=True),
    )
    assert diagnosis.classification == Classification.HEALTHY


def test_amagi_relay_when_pod_unhealthy():
    diagnosis = classify(
        relay_health=[_relay("X", False)],
        bitrate_health=[BitrateHealth(side="X", bitrate_mbps=0.0, ok=False, source="test")],
        vip_health=VipHealth(source_id="EC-REM690-Y", path_active=True, source_sending=True, source="test"),
        log_evidence=LogEvidence(),
    )
    assert diagnosis.classification == Classification.AMAGI_RELAY


def test_vip_source_ticket_295266_pattern():
    """Connected with endpoints but no bitrate — VIP not sending."""
    diagnosis = classify(
        relay_health=[_relay("X", True), _relay("Y", True)],
        bitrate_health=[
            BitrateHealth(side="X", bitrate_mbps=0.0, ok=False, source="test"),
            BitrateHealth(side="Y", bitrate_mbps=0.0, ok=False, source="test"),
        ],
        vip_health=VipHealth(
            source_id="EC-REM690-Y",
            path_active=True,
            source_sending=False,
            source="test",
        ),
        log_evidence=LogEvidence(
            connection_established=True,
            device_updated=True,
            endpoints_seen=["100.123.49.150", "100.123.49.158"],
        ),
    )
    assert diagnosis.classification == Classification.VIP_SOURCE
    assert "VIP" in diagnosis.recommended_action


def test_vip_path_when_route_down():
    diagnosis = classify(
        relay_health=[_relay("X", True)],
        bitrate_health=[BitrateHealth(side="X", bitrate_mbps=0.0, ok=False, source="test")],
        vip_health=VipHealth(source_id="EC-REM690-Y", path_active=False, source_sending=None, source="test"),
        log_evidence=LogEvidence(connection_established=True, endpoints_seen=["100.123.49.150"]),
    )
    assert diagnosis.classification == Classification.VIP_PATH
