"""Controlled relay restart with pre/post checks."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from src.diagnosis.classifier import Classification, Diagnosis, classify
from src.health.bitrate import check_bitrate
from src.health.relay import check_relay_side
from src.health.vip import check_vip
from src.integrations.kubectl import delete_pod
from src.integrations.logs import search_relay_logs
from src.registry import IngestPoint

AUDIT_LOG = Path(__file__).resolve().parents[2] / "logs" / "actions.jsonl"

RESTART_ALLOWED = {Classification.AMAGI_RELAY, Classification.INCONCLUSIVE}


@dataclass
class RestartResult:
    ingest_id: str
    sides_restarted: list[str]
    dry_run: bool
    pre_diagnosis: Diagnosis
    post_diagnosis: Diagnosis | None
    success: bool
    message: str


def _run_diagnosis(ingest: IngestPoint, sides: list[str]) -> Diagnosis:
    relay = [check_relay_side(ingest, s, ingest.sides[s]) for s in sides if s in ingest.sides]
    bitrate = [check_bitrate(ingest.id, s) for s in sides]
    vip = check_vip(ingest.vip_source_id)
    logs = search_relay_logs(
        ingest.namespace,
        ingest.sides.get("X", ingest.sides.get(list(ingest.sides.keys())[0])).relay_pod or "",
        vip_source_id=ingest.vip_source_id,
    )
    return classify(relay, bitrate, vip, logs)


def _audit(event: dict) -> None:
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_LOG.open("a") as f:
        f.write(json.dumps(event) + "\n")


def restart_ingest(
    ingest: IngestPoint,
    sides: list[str],
    dry_run: bool = True,
    post_wait_seconds: int = 120,
) -> RestartResult:
    pre = _run_diagnosis(ingest, sides)

    if pre.classification not in RESTART_ALLOWED and pre.classification != Classification.HEALTHY:
        if pre.classification == Classification.VIP_SOURCE:
            return RestartResult(
                ingest_id=ingest.id,
                sides_restarted=[],
                dry_run=dry_run,
                pre_diagnosis=pre,
                post_diagnosis=None,
                success=False,
                message="Blocked: classification is vip_source — escalate to VIP team instead.",
            )

    if pre.classification == Classification.HEALTHY:
        return RestartResult(
            ingest_id=ingest.id,
            sides_restarted=[],
            dry_run=dry_run,
            pre_diagnosis=pre,
            post_diagnosis=None,
            success=True,
            message="No restart needed — ingest appears healthy.",
        )

    restarted: list[str] = []
    for side in sides:
        cfg = ingest.sides.get(side)
        if not cfg or not cfg.relay_pod:
            continue
        delete_pod(ingest.namespace, cfg.relay_pod, dry_run=dry_run)
        restarted.append(side)

    _audit(
        {
            "ts": datetime.now(timezone.utc).isoformat(),
            "action": "restart",
            "ingest_id": ingest.id,
            "sides": restarted,
            "dry_run": dry_run,
            "pre_classification": pre.classification.value,
        }
    )

    post = None
    if not dry_run and restarted:
        time.sleep(post_wait_seconds)
        post = _run_diagnosis(ingest, sides)

    success = post.classification == Classification.HEALTHY if post else dry_run and bool(restarted)

    return RestartResult(
        ingest_id=ingest.id,
        sides_restarted=restarted,
        dry_run=dry_run,
        pre_diagnosis=pre,
        post_diagnosis=post,
        success=success,
        message=f"Restarted sides {restarted}" if not dry_run else f"Dry-run: would restart {restarted}",
    )
