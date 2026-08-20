# Ingest Relay Automation

Automate ingest point restarts and classify whether issues are on the **Amagi relay side** or the **VIP (VideoIPath) side**.

Built from the operational pattern in support ticket [#295266](https://support.amagi.tv/helpdesk/tickets/295266) (EC-REM690-Y restart).

## Quick start

```bash
# 1. Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Copy and fill in config
cp config/ingest-points.example.yaml config/ingest-points.yaml
cp .env.example .env

# 3. Run discovery (see docs/discovery-checklist.md first)
python -m src.cli discover EC-REM690-Y

# 4. Diagnose without restarting
python -m src.cli diagnose EC-REM690-Y

# 5. Restart (dry-run by default)
python -m src.cli restart EC-REM690-Y --side both --dry-run
python -m src.cli restart EC-REM690-Y --side both
```

## Project layout

```
config/           Ingest point registry and settings
docs/             Architecture, discovery checklist, runbook
src/
  health/         Pre-checks: relay pods, bitrate, VIP path
  actions/        Restart relay pods
  diagnosis/      VIP vs Amagi classification
  integrations/   kubectl, logs, VIP API, Freshdesk
scripts/          Shell helpers for manual ops
tests/            Unit tests for diagnosis logic
```

## Development phases

| Phase | Goal | Status |
|-------|------|--------|
| 0 | Discovery — document APIs, namespaces, credentials | Start here |
| 1 | Diagnostic-only CLI (`diagnose`) | Scaffolded |
| 2 | Controlled restart with pre/post checks | Scaffolded |
| 3 | Ticket/Slack trigger + auto RCA | Future |

See [docs/getting-started.md](docs/getting-started.md) for the full step-by-step dev guide.
