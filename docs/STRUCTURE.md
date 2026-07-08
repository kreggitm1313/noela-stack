# Struktur folder — NOELA Stack

Tata letak monorepo mengikuti pemisahan **source / config / data / docs / tests**.

```text
noela-stack/
├── auto_push.py
├── pyproject.toml
├── README.md
├── .gitignore
├── .env.example                 # template env (tanpa secret nyata)
│
├── configs/                     # konfigurasi non-secret
│   ├── rules.yaml
│   └── risk.yaml
│
├── data/                        # runtime artifacts (gitignored isi-nya)
│   ├── cache/                   # OHLCV CSV
│   ├── logs/                    # decision JSONL
│   ├── reports/                 # backtest / sweep JSON
│   └── exports/
│
├── docs/                        # dokumentasi manusia
│   └── STRUCTURE.md
│
├── examples/                    # skrip demo end-to-end
│   └── run_all.py
│
├── packages/                    # kode aplikasi (installable)
│   ├── core/
│   ├── noela_v2/
│   ├── multi_agent/
│   ├── data_feed/
│   ├── backtest/
│   ├── base_meme/
│   ├── brand_content/
│   ├── agent_economy/
│   └── noela_stack/             # CLI
│
├── prompts/                     # prompt library (markdown)
│   ├── agents/
│   ├── brand/
│   └── noela/
│
├── scripts/                     # utilitas ops (opsional mirror tools)
│   └── README.md
│
└── tests/
    ├── test_core_and_noela.py
    └── test_data_feed_backtest.py
```

## Aturan penempatan

| Jenis file | Letak |
|------------|--------|
| Logic trading / agent | `packages/*` |
| Config yang aman di-commit | `configs/` |
| API keys / secrets | `.env` (local only) |
| Cache & hasil backtest | `data/**` (ignore) |
| Demo | `examples/` |
| Prompt LLM | `prompts/` |
| Ops scripts | root (`auto_push.py`) atau `scripts/` |

## Import path

Package di-load dari `packages/` via:

```bash
pip install -e .
# atau
export PYTHONPATH=packages
```
