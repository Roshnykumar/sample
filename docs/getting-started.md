# Getting Started — Ingest Relay Automation

This guide walks you through building the automation from zero.

## Phase 0: Discovery (do this first)

Before writing code, answer these questions for **one** ingest point (e.g. `EC-REM690-Y`):

### 1. How do you restart today?

From ticket #295266, the manual flow was:
- Delete `in-relay-*` Kubernetes pods on X and Y sides
- Pods are recreated automatically by the deployment

**Your task:** Confirm this for your environment.

```bash
# Find relay pods for an ingest point
kubectl get pods -A | grep in-relay
kubectl get pods -A | grep EC-REM690

# Check which namespace (from ticket logs: automationx2b)
kubectl get pods -n automationx2b | grep in-relay
```

Document in `config/ingest-points.yaml`:
- Namespace
- Pod name patterns (or labels) for X and Y
- Whether restart = `kubectl delete pod` or an internal API

### 2. Where is bitrate monitored?

The ticket checked "bitrate on X or Y". Find where that lives:

- Grafana dashboard URL?
- Prometheus metric name?
- Internal API endpoint?
- Relay pod logs/metrics?

**Your task:** Get one working query for "is bitrate > 0 on side X?"

### 3. How do you check VIP (VideoIPath)?

Ritesh's RCA used Targon/TR07 logs plus VIP path status. Find:

- VideoIPath API base URL and auth
- How to query: source `EC-REM690-Y` → relay destination
- What "path active" vs "source sending" means in VIP terms

**Your task:** One API call or UI path that returns VIP route status.

### 4. Where are Targon/TR07 logs?

From the ticket, key log lines were in:
- `device_manager.go` — device add/update, endpoints
- `videoipath_service.go` — connect requests

**Your task:** Find log source (Loki, CloudWatch, kubectl logs) and namespace/pod labels.

### 5. Credentials and access

| System | What you need |
|--------|----------------|
| Kubernetes | `kubectl` context with pod delete permission in relay namespace |
| VIP API | API key or service account |
| Logs | Query access (Loki/Grafana API or kubectl) |
| Freshdesk (optional) | API key for ticket updates |

Store secrets in `.env` (never commit). See `.env.example`.

---

## Phase 1: Build the diagnostic CLI

Goal: `python -m src.cli diagnose EC-REM690-Y` returns a structured report.

### Step 1.1 — Fill in the registry

Edit `config/ingest-points.yaml` with real values from discovery:

```yaml
EC-REM690:
  customer: Versant Media
  namespace: automationx2b
  sides:
    X:
      relay_pod: in-relay-faf6a057-1091-4106-85b4-a42a5114c05e-f4c7966b7-rx2h7
    Y:
      relay_pod: in-relay-f40b1ffb-4027-45b3-9c57-a9ecf55baa00-6556db7778-mpdqj
  vip_source_id: EC-REM690-Y
  endpoints:
    - 100.123.49.150:5004
    - 100.123.49.158:5004
```

### Step 1.2 — Implement one integration at a time

Work in this order (each is independently testable):

1. **`src/integrations/kubectl.py`** — pod status, delete pod
2. **`src/health/relay.py`** — is relay pod Running?
3. **`src/integrations/logs.py`** — search for connect/device log lines
4. **`src/health/bitrate.py`** — stub first, wire real source when found
5. **`src/health/vip.py`** — stub first, wire VIP API when found

Test each with:

```bash
python -m src.cli discover EC-REM690-Y   # raw integration output
python -m src.cli diagnose EC-REM690-Y   # full report
```

### Step 1.3 — Wire diagnosis classifier

`src/diagnosis/classifier.py` encodes the RCA rules from ticket #295266:

| Condition | Classification |
|-----------|----------------|
| Relay pod not Running | `amagi_relay` |
| Connection up, endpoints correct, no bitrate, VIP path up | `vip_source` |
| Connection up, no bitrate, VIP path down | `vip_path` |
| Connection up, bitrate OK | `healthy` |
| Unknown / partial data | `inconclusive` |

Add unit tests in `tests/test_classifier.py` before connecting live systems.

---

## Phase 2: Add controlled restart

Goal: `python -m src.cli restart EC-REM690-Y --side both`

### Safety rules (implement all of these)

1. **Dry-run by default** — require `--execute` or omit `--dry-run` explicitly
2. **Pre-check** — run `diagnose` first; refuse restart if classification is `vip_source` or `healthy`
3. **Post-check** — wait N seconds, re-check bitrate, report success/failure
4. **Audit log** — write JSON lines to `logs/actions.jsonl`

### Restart flow

```
diagnose → classify → [if amagi_relay] → delete pod(s) → wait → diagnose → report
```

---

## Phase 3: Cursor Automation / triggers

Once Phase 1–2 work manually:

1. **Cursor Automation** — trigger on Slack/Freshdesk with ingest point ID
2. **Environment** — add `kubectl`, API keys, config to Cursor environment.json
3. **MCP or webhook** — Freshdesk new ticket matching `restart EC-*`

Prompt template for the automation:

```
Given ingest point {id}:
1. Run: python -m src.cli diagnose {id}
2. If classification is amagi_relay: run restart with --execute
3. Post RCA summary to the ticket/thread
```

---

## Recommended dev order (day 1)

| # | Task | Output |
|---|------|--------|
| 1 | Complete `docs/discovery-checklist.md` for EC-REM690-Y | Filled checklist |
| 2 | `config/ingest-points.yaml` with real pod names | Working registry |
| 3 | `kubectl.py` — get pod status | `discover` shows pod state |
| 4 | `classifier.py` + tests | Tests pass with mock data |
| 5 | `diagnose` end-to-end with stubs | JSON report |
| 6 | Wire real bitrate + VIP when APIs found | Accurate classification |
| 7 | `restart` with dry-run + post-check | Safe restart path |

---

## Running tests

```bash
pytest tests/ -v
```

## Next repo to connect

This scaffold lives in a starter repo. For production, either:

- Move this structure into your **ops/infrastructure repo**, or
- Point the Cursor Cloud Agent environment at the repo that already has kubectl/VIP access
