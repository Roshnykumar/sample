"""Targon / TR07 log search integration (stub — wire to Loki or kubectl logs)."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class LogEvidence:
    connection_established: bool = False
    device_updated: bool = False
    last_connect_at: datetime | None = None
    endpoints_seen: list[str] = field(default_factory=list)
    raw_lines: list[str] = field(default_factory=list)
    source: str = "stub"


def search_relay_logs(
    namespace: str,
    pod_pattern: str,
    lookback_minutes: int = 60,
    vip_source_id: str = "",
) -> LogEvidence:
    """
  Search logs for connect/device patterns from ticket #295266 RCA.

  TODO: Replace kubectl logs stub with Loki/Grafana API once discovered.
  """
    evidence = LogEvidence(source="kubectl_logs")

    # Try kubectl logs on pods matching pattern (first pod found)
    try:
        list_result = subprocess.run(
            ["kubectl", "get", "pods", "-n", namespace, "-o", "name"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        evidence.raw_lines.append("kubectl not available — skipping log search")
        return evidence

    if list_result.returncode != 0:
        evidence.raw_lines.append(f"Could not list pods: {list_result.stderr.strip()}")
        return evidence

    pods = [
        line.replace("pod/", "")
        for line in list_result.stdout.splitlines()
        if pod_pattern.split("-")[0] in line or pod_pattern in line
    ]
    if not pods:
        evidence.raw_lines.append(f"No pods matching '{pod_pattern}' in {namespace}")
        return evidence

    pod = pods[0]
    try:
        log_result = subprocess.run(
            [
                "kubectl",
                "logs",
                pod,
                "-n",
                namespace,
                f"--since={lookback_minutes}m",
                "--tail=500",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        evidence.raw_lines.append("kubectl not available — skipping log fetch")
        return evidence
    if log_result.returncode != 0:
        evidence.raw_lines.append(f"Could not fetch logs: {log_result.stderr.strip()}")
        return evidence

    for line in log_result.stdout.splitlines():
        if vip_source_id and vip_source_id in line:
            evidence.raw_lines.append(line)
        if "started a connect request for" in line:
            evidence.connection_established = True
            evidence.raw_lines.append(line)
        if "updating device" in line or "Adding device" in line:
            evidence.device_updated = True
            evidence.raw_lines.append(line)
            for ep in ("100.123.49.150", "100.123.49.158"):
                if ep in line and ep not in evidence.endpoints_seen:
                    evidence.endpoints_seen.append(ep)

    evidence.last_connect_at = datetime.now(timezone.utc) if evidence.connection_established else None
    return evidence
