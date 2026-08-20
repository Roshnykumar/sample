"""CLI entry point for ingest relay automation."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from dotenv import load_dotenv

from src.actions.restart import restart_ingest
from src.diagnosis.classifier import classify
from src.health.bitrate import check_bitrate
from src.health.relay import check_relay_side
from src.health.vip import check_vip
from src.integrations.logs import search_relay_logs
from src.registry import get_ingest_point


def _sides_for(ingest, side_arg: str) -> list[str]:
    if side_arg == "both":
        return ingest.side_ids()
    return [side_arg.upper()]


def cmd_discover(ingest_id: str) -> int:
    ingest = get_ingest_point(ingest_id)
    report = {
        "ingest": asdict(ingest),
        "relay": {},
        "logs": None,
    }
    for side in ingest.side_ids():
        cfg = ingest.sides[side]
        report["relay"][side] = asdict(check_relay_side(ingest, side, cfg))

    first_pod = next((c.relay_pod for c in ingest.sides.values() if c.relay_pod), "")
    report["logs"] = asdict(
        search_relay_logs(ingest.namespace, first_pod, vip_source_id=ingest.vip_source_id)
    )

    print(json.dumps(report, indent=2, default=str))
    return 0


def cmd_diagnose(ingest_id: str, side_arg: str) -> int:
    ingest = get_ingest_point(ingest_id)
    sides = _sides_for(ingest, side_arg)

    relay = [check_relay_side(ingest, s, ingest.sides[s]) for s in sides]
    bitrate = [check_bitrate(ingest.id, s) for s in sides]
    vip = check_vip(ingest.vip_source_id)
    first_pod = next((ingest.sides[s].relay_pod for s in sides if ingest.sides[s].relay_pod), "")
    logs = search_relay_logs(ingest.namespace, first_pod, vip_source_id=ingest.vip_source_id)
    diagnosis = classify(relay, bitrate, vip, logs)

    report = {
        "ingest_id": ingest.id,
        "sides": sides,
        "relay": [asdict(r) for r in relay],
        "bitrate": [asdict(b) for b in bitrate],
        "vip": asdict(vip),
        "logs": asdict(logs),
        "diagnosis": asdict(diagnosis),
    }
    print(json.dumps(report, indent=2, default=str))
    return 0


def cmd_restart(ingest_id: str, side_arg: str, dry_run: bool) -> int:
    ingest = get_ingest_point(ingest_id)
    sides = _sides_for(ingest, side_arg)
    result = restart_ingest(ingest, sides, dry_run=dry_run)
    print(json.dumps(asdict(result), indent=2, default=str))
    return 0 if result.success or dry_run else 1


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Ingest relay automation")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in [
        ("discover", "Raw integration output for one ingest point"),
        ("diagnose", "Full health report and VIP vs Amagi classification"),
        ("restart", "Restart relay pod(s) with pre-checks"),
    ]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("ingest_id", help="e.g. EC-REM690-Y")
        if name in ("diagnose", "restart"):
            p.add_argument("--side", choices=["X", "Y", "both"], default="both")
        if name == "restart":
            p.add_argument("--dry-run", action="store_true", default=True)
            p.add_argument("--execute", action="store_true", help="Actually delete pods")

    args = parser.parse_args()

    try:
        if args.command == "discover":
            return cmd_discover(args.ingest_id)
        if args.command == "diagnose":
            return cmd_diagnose(args.ingest_id, args.side)
        if args.command == "restart":
            dry_run = not args.execute
            return cmd_restart(args.ingest_id, args.side, dry_run=dry_run)
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
