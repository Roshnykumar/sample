# VS Code Quick Start

Run everything from VS Code Terminal (`Ctrl+`` ` or **View → Terminal**).

## Before you start

You need on your machine:

- **Python 3.10+**
- **Git**
- **kubectl** (configured to your relay cluster) — optional for first day
- **VS Code** with Python extension (recommended)

## Step 0 — Get the code

In VS Code Terminal:

```bash
git fetch origin
git checkout cursor/ingest-relay-automation-8878
```

Or clone the repo and open the folder: **File → Open Folder**.

---

## Step 1 — One-time setup (run once)

Copy-paste these in the VS Code terminal, from the project root:

```bash
# Create virtual environment (Windows: use py -3 -m venv .venv)
python3 -m venv .venv

# Activate it
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

# Install packages
pip install -r requirements.txt

# Create local config (not committed to git)
cp config/ingest-points.example.yaml config/ingest-points.yaml
cp .env.example .env
```

**Or use VS Code tasks:** `Ctrl+Shift+P` → **Tasks: Run Task** → pick **1. Setup: install dependencies**, then **2. Setup: copy config files**.

---

## Step 2 — Verify the project works (no cluster needed)

```bash
# Run classification unit tests
python -m pytest tests/ -v
```

Expected: **4 passed**.

```bash
# Run diagnose (will show stubs until you configure APIs)
python -m src.cli diagnose EC-REM690-Y
```

Expected: JSON output with `"classification": "amagi_relay"` or `"inconclusive"` if kubectl/APIs are missing.

**VS Code task:** **3. Test: run unit tests**

---

## Step 3 — Discovery (manual ops commands)

Before changing code, confirm how your environment works. Run in terminal:

```bash
# Find relay pods
kubectl get pods -A | grep in-relay
kubectl get pods -A | grep EC-REM690

# Check namespace from ticket #295266
kubectl get pods -n automationx2b | grep in-relay

# Test pod status for X side
kubectl get pod in-relay-faf6a057-1091-4106-85b4-a42a5114c05e-f4c7966b7-rx2h7 -n automationx2b
```

Fill in `docs/discovery-checklist.md`, then edit **`config/ingest-points.yaml`** with real namespace and pod names.

---

## Step 4 — Run the automation CLI (in order)

Always run from project root with venv activated.

| Order | Command | What it does |
|-------|---------|--------------|
| 1 | `python -m src.cli discover EC-REM690-Y` | Raw pod + log data |
| 2 | `python -m src.cli diagnose EC-REM690-Y` | Full report + VIP vs Amagi |
| 3 | `python -m src.cli restart EC-REM690-Y --side both --dry-run` | Simulates restart (safe) |
| 4 | `python -m src.cli restart EC-REM690-Y --side both --execute` | **Real restart** — only when ready |

Side options: `--side X`, `--side Y`, or `--side both`.

**VS Code tasks:** **4**, **5**, **6** match discover / diagnose / restart dry-run.

**All-in-one script:**

```bash
bash scripts/smoke-test.sh EC-REM690-Y both
```

---

## Step 5 — Configure APIs (when you have them)

Edit `.env`:

```env
VIP_API_URL=https://your-vip-api
VIP_API_TOKEN=...
BITRATE_API_URL=https://your-metrics-api
BITRATE_API_TOKEN=...
```

Re-run:

```bash
python -m src.cli diagnose EC-REM690-Y
```

---

## VS Code tips

### Run tasks from the menu

1. `Ctrl+Shift+P` (Mac: `Cmd+Shift+P`)
2. Type **Tasks: Run Task**
3. Pick numbered task **1** through **7**

### Debug the CLI

Create `.vscode/launch.json` or run:

```bash
PYTHONPATH=. python3 -m src.cli diagnose EC-REM690-Y
```

Set breakpoints in `src/diagnosis/classifier.py` or `src/cli.py`.

### Files to edit first

| File | Purpose |
|------|---------|
| `config/ingest-points.yaml` | Pod names, namespace, VIP source ID |
| `.env` | API URLs and tokens |
| `src/health/bitrate.py` | Wire your bitrate API |
| `src/health/vip.py` | Wire VideoIPath API |

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `kubectl not found` | Install kubectl, run `kubectl config use-context <your-context>` |
| `Unknown ingest point` | Add entry to `config/ingest-points.yaml` |
| `BITRATE_API_URL not configured` | Normal until Step 5 — fill `.env` |
| `ModuleNotFoundError: src` | Run from project root; use `python -m src.cli` not `python src/cli.py` |
| venv fails on Ubuntu | `sudo apt install python3-venv` then recreate `.venv` |
