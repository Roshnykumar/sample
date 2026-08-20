"""Load ingest point registry from YAML config."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


@dataclass
class SideConfig:
    relay_pod: str | None = None
    relay_label: str | None = None


@dataclass
class IngestPoint:
    id: str
    customer: str = ""
    namespace: str = ""
    sides: dict[str, SideConfig] = field(default_factory=dict)
    vip_source_id: str = ""
    endpoints: list[str] = field(default_factory=list)
    interface_ips: list[str] = field(default_factory=list)
    log_selector: dict[str, str] = field(default_factory=dict)

    def side_ids(self) -> list[str]:
        return list(self.sides.keys())


def _parse_side(raw: dict[str, Any]) -> SideConfig:
    return SideConfig(
        relay_pod=raw.get("relay_pod"),
        relay_label=raw.get("relay_label"),
    )


def _parse_ingest(ingest_id: str, raw: dict[str, Any]) -> IngestPoint:
    sides = {name: _parse_side(cfg) for name, cfg in raw.get("sides", {}).items()}
    return IngestPoint(
        id=ingest_id,
        customer=raw.get("customer", ""),
        namespace=raw.get("namespace", ""),
        sides=sides,
        vip_source_id=raw.get("vip_source_id", ""),
        endpoints=raw.get("endpoints", []),
        interface_ips=raw.get("interface_ips", []),
        log_selector=raw.get("log_selector", {}),
    )


def load_registry(path: Path | None = None) -> dict[str, IngestPoint]:
    config_path = path or CONFIG_DIR / "ingest-points.yaml"
    if not config_path.exists():
        example = CONFIG_DIR / "ingest-points.example.yaml"
        if example.exists():
            config_path = example
        else:
            raise FileNotFoundError(
                f"No registry found. Copy config/ingest-points.example.yaml to {CONFIG_DIR / 'ingest-points.yaml'}"
            )

    with config_path.open() as f:
        raw = yaml.safe_load(f) or {}

    return {ingest_id: _parse_ingest(ingest_id, data) for ingest_id, data in raw.items()}


def get_ingest_point(ingest_id: str, path: Path | None = None) -> IngestPoint:
    """Lookup by full ID (EC-REM690-Y) or base ID (EC-REM690)."""
    registry = load_registry(path)
    if ingest_id in registry:
        return registry[ingest_id]

    base = ingest_id.rsplit("-", 1)[0] if "-" in ingest_id else ingest_id
    if base in registry:
        point = registry[base]
        point.id = ingest_id
        return point

    known = ", ".join(sorted(registry))
    raise KeyError(f"Unknown ingest point '{ingest_id}'. Known: {known}")
