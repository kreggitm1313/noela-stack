# NOELA Stack

**NOELA Sniper v2 + Multi-Agent Trading System**

Monorepo Python untuk riset & paper trading: rule engine, confluence scoring, liquidity sweep, risk manager, multi-agent crew, Base meme filter, content tools, data feed, dan backtest.

> ⚠️ Bukan financial advice. Trading crypto berisiko tinggi. Default executor = paper/dry-run.

---

## Struktur proyek

```text
noela-stack/
├── auto_push.py          # helper git add → commit → push
├── pyproject.toml        # package metadata & deps
├── README.md
├── .gitignore
├── configs/              # rules.yaml, risk.yaml (non-secret)
├── data/                 # runtime (cache/logs/reports) — di-ignore git
│   ├── cache/
│   ├── logs/
│   ├── reports/
│   └── exports/
├── docs/                 # dokumentasi tambahan
├── examples/             # skrip demo
├── packages/             # source code utama
│   ├── core/             # types, decision log, scoring
│   ├── noela_v2/         # sniper: rules, confluence, liquidity, risk
│   ├── multi_agent/      # Leader / Researcher / Executor / Risk Guardian
│   ├── data_feed/        # Binance public + cache + features
│   ├── backtest/         # engine, metrics, parameter sweep
│   ├── base_meme/        # Base token safety scoring
│   ├── brand_content/    # thread X, calendar, prompt library
│   ├── agent_economy/    # hire/reward agents (experimental)
│   └── noela_stack/      # CLI entrypoint
├── prompts/              # prompt library (agents + brand)
├── scripts/              # utilitas operasional
└── tests/                # pytest
```

---

## Setup cepat

```bash
cd noela-stack
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Atau tanpa install editable:

```bash
export PYTHONPATH=packages
```

---

## CLI utama

```bash
# Demo semua modul
PYTHONPATH=packages python -m noela_stack.cli demo-all

# Data feed + backtest
PYTHONPATH=packages python -m noela_stack.cli fetch --symbol BTCUSDT --interval 15m --limit 500
PYTHONPATH=packages python -m noela_stack.cli backtest --symbol BTCUSDT --interval 15m --limit 500

# Parameter sweep
PYTHONPATH=packages python -m noela_stack.cli sweep --symbol BTCUSDT --interval 15m --limit 1000
```

---

## Modul ringkas

| Package | Fungsi |
|---------|--------|
| `noela_v2` | Sniper: confluence 0–100, liquidity sweep + fakeout, risk sizing |
| `multi_agent` | Pipeline agent + decision log transparan |
| `data_feed` | OHLCV Binance (public), cache CSV, fitur ATR/RSI/session |
| `backtest` | Bar-walk backtest + grid search |
| `base_meme` | Filter token Base → Safe to Ape / High Risk |
| `brand_content` | Thread X, calendar, prompt PFP/banner |
| `agent_economy` | Market job antar-agent (eksperimental) |

---

## Auto push (git helper)

Script `auto_push.py` menjalankan alur aman: **add → commit → push** (tanpa force-push).

### Prasyarat (sekali saja)

```bash
cd noela-stack
git init
git remote add origin <URL_REPO_GITHUB_KAMU>
git branch -M main

# Commit pertama manual (opsional)
git add .
git commit -m "chore: initial commit"
git push -u origin main
```

### Cara menjalankan

```bash
# Pesan commit otomatis (timestamp UTC)
python auto_push.py

# Pesan custom
python auto_push.py -m "feat: improve risk manager"

# Lihat aksi tanpa mengubah repo
python auto_push.py --dry-run

# Commit lokal saja, jangan push
python auto_push.py --no-push -m "wip: experiment"

# Minta konfirmasi sebelum push
python auto_push.py --confirm -m "fix: confluence scoring"
```

### Tips aman

- Jangan commit file secret (`.env`, key, mnemonic) — sudah di `.gitignore`
- Jangan pakai force push; script ini **sengaja** tidak mendukungnya
- Review `git status` / `git diff` sebelum push penting

---

## Tests

```bash
PYTHONPATH=packages pytest -q
```

---

## Konfigurasi

- `configs/rules.yaml` — rule engine deklaratif  
- `configs/risk.yaml` — equity, risk %, max daily loss, partials  
- `prompts/` — system prompts agent  

Jangan simpan API key di folder `configs/`. Pakai `.env` (di-ignore) atau secret manager.

---

## Disclaimer

Proyek ini untuk **riset, edukasi, dan paper trading**. Tidak ada jaminan profit. Kamu bertanggung jawab penuh atas modal dan eksekusi live.
