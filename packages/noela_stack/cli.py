"""Unified CLI demos for the whole stack."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

# Ensure packages are importable when run as script
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages"))


def cmd_demo_sniper(_: argparse.Namespace) -> None:
    from core.types import MarketContext, Timeframe
    from noela_v2.liquidity import Candle
    from noela_v2.sniper import NoelaSniper

    sniper = NoelaSniper.from_config_dir(ROOT / "configs")
    # Synthetic sweep-low reclaim candles
    base = 100.0
    candles = []
    for i in range(30):
        o = base + i * 0.05
        candles.append(Candle(o, o + 0.4, o - 0.3, o + 0.1, volume=1000 + i * 10))
    # swing low area then sweep + reclaim
    candles.append(Candle(101.5, 101.7, 100.2, 101.4, volume=900))
    candles.append(Candle(101.4, 101.6, 100.3, 101.3, volume=950))
    candles.append(Candle(101.3, 101.5, 100.1, 101.2, volume=1000))  # equal lows ~100.2
    candles.append(Candle(101.2, 101.4, 99.7, 101.1, volume=2500))  # sweep low + reclaim

    ctx = MarketContext(
        symbol="BTCUSDT",
        timeframe=Timeframe.M5,
        price=candles[-1].close,
        atr=0.8,
        extras={
            "htf_bias": "bullish",
            "rsi": 52,
            "session": "london_ny_overlap",
            "structure": "bullish_choch",
            "volume_ratio": 2.1,
        },
    )
    result = sniper.analyze(ctx, candles=candles)
    sig = result["signal"]
    risk = result["risk"]
    conf = result["confluence"]
    sweep = result["sweep"]
    print("=== NOELA Sniper v2 ===")
    print(f"Side: {sig.side.value} | Conf: {sig.confidence} | Grade: {sig.metadata.get('grade')}")
    print(f"Entry: {sig.entry} SL: {sig.stop_loss} TPs: {sig.take_profits}")
    print(f"Sweep: {sweep.sweep_type.value if sweep else None} / {sweep.quality.value if sweep else None} fakeout={sweep.is_fakeout if sweep else None}")
    print(f"Risk approved: {risk.approved} size={risk.position_size_units} risk_usd={risk.risk_usd}")
    print("Reasons:")
    for r in (sig.reasons or [])[:8]:
        print(f"  - {r}")
    print(f"Confluence tradeable: {conf.tradeable}")


def cmd_demo_crew(args: argparse.Namespace) -> None:
    from core.types import MarketContext, Timeframe
    from multi_agent.framework import TradingCrew
    from noela_v2.liquidity import Candle
    from noela_v2.sniper import NoelaSniper

    sniper = NoelaSniper.from_config_dir(ROOT / "configs")
    crew = TradingCrew(sniper=sniper, log_path=str(ROOT / "data/logs/decisions.jsonl"))
    candles = [
        Candle(100 + i * 0.1, 100 + i * 0.1 + 0.3, 100 + i * 0.1 - 0.2, 100 + i * 0.1 + 0.05, 1000)
        for i in range(25)
    ]
    candles.append(Candle(102.5, 102.8, 101.0, 102.4, 1800))
    candles.append(Candle(102.4, 102.6, 100.5, 102.3, 2200))  # sweep-ish

    ctx = MarketContext(
        symbol="ETHUSDT",
        timeframe=Timeframe.M5,
        price=candles[-1].close,
        atr=0.5,
        extras={"htf_bias": "bullish", "rsi": 48},
    )
    out = crew.run(ctx, candles=candles, mode=args.mode, dry_run=True)
    print("=== Multi-Agent Crew ===")
    print(f"Mode: {args.mode}")
    print(f"Signal: {out['signal'].side.value} conf={out['signal'].confidence}")
    print(f"Risk: approved={out['risk'].approved} units={out['risk'].position_size_units}")
    print(f"Order: {out['order'].get('status')}")
    print(f"Decisions logged: {len(out['decisions'])}")
    print(f"Bus messages: {len(out['messages'])}")


def cmd_demo_meme(_: argparse.Namespace) -> None:
    from base_meme.filters import TokenSnapshot
    from base_meme.scanner import BaseMemeScanner

    tokens = [
        TokenSnapshot(
            address="0xsafe0001",
            symbol="BUILD",
            liquidity_usd=80_000,
            liquidity_locked=True,
            lock_days=180,
            renounced=True,
            buy_tax_pct=0,
            sell_tax_pct=0,
            holder_count=1200,
            top10_holder_pct=22,
            team_wallet_pct=2,
            contract_verified=True,
        ),
        TokenSnapshot(
            address="0xrug0002",
            symbol="MOON",
            liquidity_usd=3_000,
            liquidity_locked=False,
            renounced=False,
            buy_tax_pct=12,
            sell_tax_pct=25,
            holder_count=40,
            top10_holder_pct=78,
            team_wallet_pct=30,
            team_wallets_flagged=True,
            honeypot=False,
        ),
    ]
    scanner = BaseMemeScanner()
    print("=== Base Meme Safety ===")
    for r in scanner.rank(tokens):
        print(r.telegram_summary)
        print("---")


def cmd_demo_brand(_: argparse.Namespace) -> None:
    from brand_content.thread_gen import ChartAnalysisInput, ThreadGenerator
    from brand_content.schedule import ContentCalendar
    from brand_content.prompt_lib import BrandPromptLibrary

    gen = ThreadGenerator()
    thread = gen.from_chart(
        ChartAnalysisInput(
            symbol="BTCUSDT",
            bias="bullish",
            timeframe="15m",
            setup="liquidity sweep low + reclaim",
            confluence_score=78,
            entry=64250,
            stop=63800,
            targets=[64800, 65200, 66000],
            key_levels=["eq lows 63900", "PDH 65500"],
            notes="NY session. Wait for close reclaim.",
        )
    )
    print("=== X Thread ===")
    print(gen.format_thread(thread))
    print("\n=== Reply ideas ===")
    for r in gen.reply_ideas("liquidity sweeps"):
        print(f"- {r}")
    cal = ContentCalendar()
    cal.week_plan(date.today())
    print("\n" + cal.as_markdown())
    lib = BrandPromptLibrary()
    print("\n=== PFP prompt ===")
    print(lib.pfp())


def cmd_demo_economy(_: argparse.Namespace) -> None:
    from agent_economy.market import AgentMarket

    market = AgentMarket()
    market.register_handler(
        "research",
        lambda job: {"success": True, "quality": 85, "summary": f"researched: {job.description}"},
    )
    market.register_handler(
        "risk",
        lambda job: {"success": True, "quality": 90, "summary": "risk ok"},
    )
    job = market.post_job("noela_leader", "research", "Map BTC liquidity pools H1", budget=10)
    market.bid(job.id, "researcher_v1", price=4, pitch="fast HTF scan")
    market.bid(job.id, "researcher_v2", price=6, pitch="deep + volume profile")
    # seed rep
    market.ledger.ensure("researcher_v1").reputation = 70
    market.ledger.ensure("researcher_v2").reputation = 88
    market.hire_best(job.id)
    market.run_job(job.id)
    print("=== Agent Economy ===")
    print(f"Job {job.id} status={job.status.value} assignee={job.assignee}")
    print(f"Result: {job.result}")
    print("Leaderboard:")
    for s in market.ledger.leaderboard():
        print(f"  {s.agent_id}: rep={s.reputation} reward={s.total_reward:.2f} jobs={s.jobs_done}")


def cmd_demo_all(args: argparse.Namespace) -> None:
    for fn in (cmd_demo_sniper, cmd_demo_crew, cmd_demo_meme, cmd_demo_brand, cmd_demo_economy):
        print("\n" + "=" * 60 + "\n")
        if fn is cmd_demo_crew:
            fn(args)
        else:
            fn(args)


def cmd_fetch(args: argparse.Namespace) -> None:
    from data_feed.binance import BinanceFeed
    from data_feed.cache import CandleCache
    from data_feed.synthetic import SyntheticFeed

    cache = CandleCache(ROOT / "data" / "cache")
    if args.source == "synthetic":
        feed = SyntheticFeed(seed=args.seed)
        bars = list(
            feed.fetch_ohlcv(args.symbol, args.interval, limit=args.limit, start_price=args.start_price)
        )
        cache.save(args.symbol, args.interval, bars)
        src = "synthetic"
    else:
        feed = BinanceFeed(cache=cache, use_cache=not args.no_cache)
        try:
            bars = feed.fetch_ohlcv(
                args.symbol,
                args.interval,
                limit=args.limit,
                force_refresh=args.refresh,
            )
            src = "binance"
        except Exception as exc:  # noqa: BLE001
            print(f"Binance fetch failed ({exc}); falling back to synthetic.")
            bars = list(
                SyntheticFeed(seed=args.seed).fetch_ohlcv(
                    args.symbol, args.interval, limit=args.limit, start_price=args.start_price
                )
            )
            cache.save(args.symbol, args.interval, bars)
            src = "synthetic-fallback"

    path = cache.path_for(args.symbol, args.interval)
    print(f"=== Fetch {args.symbol} {args.interval} ===")
    print(f"Source: {src} | Bars: {len(bars)}")
    print(f"Range: {bars[0].ts.isoformat()} → {bars[-1].ts.isoformat()}")
    print(f"Last close: {bars[-1].close}")
    print(f"Cache: {path}")


def cmd_backtest(args: argparse.Namespace) -> None:
    from backtest.engine import BacktestConfig, BacktestEngine
    from backtest.report import print_report, save_report
    from data_feed.binance import BinanceFeed
    from data_feed.cache import CandleCache
    from data_feed.synthetic import SyntheticFeed

    cache = CandleCache(ROOT / "data" / "cache")
    bars = None
    if args.source == "cache":
        bars = cache.load(args.symbol, args.interval)
        if not bars:
            print("Cache miss — try: noela fetch ... or --source binance/synthetic")
            return
        bars = bars[-args.limit :] if args.limit else bars
    elif args.source == "synthetic":
        bars = list(
            SyntheticFeed(seed=args.seed).fetch_ohlcv(
                args.symbol, args.interval, limit=args.limit, start_price=args.start_price
            )
        )
        cache.save(args.symbol, args.interval, bars)
    else:
        try:
            bars = BinanceFeed(cache=cache, use_cache=not args.no_cache).fetch_ohlcv(
                args.symbol,
                args.interval,
                limit=args.limit,
                force_refresh=args.refresh,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"Binance fetch failed ({exc}); using synthetic.")
            bars = list(
                SyntheticFeed(seed=args.seed).fetch_ohlcv(
                    args.symbol, args.interval, limit=args.limit, start_price=args.start_price
                )
            )

    cfg = BacktestConfig(
        symbol=args.symbol.upper().replace("/", ""),
        interval=args.interval,
        warmup=args.warmup,
        starting_equity=args.equity,
        min_confluence=args.min_confluence,
        max_positions=args.max_positions,
        cooldown_bars=args.cooldown,
        require_sweep_reclaim=args.require_sweep,
        config_dir=ROOT / "configs",
    )
    engine = BacktestEngine(cfg)
    result = engine.run(bars)
    print_report(result, show_trades=args.show_trades)

    out = args.output
    if out:
        path = Path(out)
        if not path.is_absolute():
            path = ROOT / path
        save_report(result, path)
        print(f"\nReport saved: {path}")
    else:
        default = ROOT / "data" / "reports" / f"bt_{cfg.symbol}_{cfg.interval}.json"
        save_report(result, default)
        print(f"\nReport saved: {default}")


def cmd_sweep(args: argparse.Namespace) -> None:
    from backtest.sweep import filter_and_rank, format_top_table, run_grid, save_sweep
    from data_feed.binance import BinanceFeed
    from data_feed.cache import CandleCache
    from data_feed.synthetic import SyntheticFeed

    cache = CandleCache(ROOT / "data" / "cache")
    if args.source == "cache":
        bars = cache.load(args.symbol, args.interval)
        if not bars:
            print("Cache miss — run fetch first or use --source binance")
            return
        bars = bars[-args.limit :] if args.limit else bars
    elif args.source == "synthetic":
        bars = list(
            SyntheticFeed().fetch_ohlcv(args.symbol, args.interval, limit=args.limit)
        )
    else:
        try:
            bars = BinanceFeed(cache=cache).fetch_ohlcv(
                args.symbol, args.interval, limit=args.limit, force_refresh=args.refresh
            )
        except Exception as exc:  # noqa: BLE001
            print(f"Binance failed ({exc}); using cache/synthetic")
            bars = cache.load(args.symbol, args.interval) or list(
                SyntheticFeed().fetch_ohlcv(args.symbol, args.interval, limit=args.limit)
            )

    print(f"Sweep {args.symbol} {args.interval} | bars={len(bars)}")
    rows = run_grid(
        bars,
        symbol=args.symbol.upper().replace("/", ""),
        interval=args.interval,
        warmup=args.warmup,
        equity=args.equity,
        config_dir=ROOT / "configs",
    )
    top = filter_and_rank(
        rows, min_pf=args.min_pf, min_trades=args.min_trades, top_n=args.top, sort_by="win_rate"
    )
    print("\n" + format_top_table(top))
    out = Path(args.output) if args.output else (
        ROOT / "data" / "reports" / f"sweep_{args.symbol}_{args.interval}.json"
    )
    if not out.is_absolute():
        out = ROOT / out
    save_sweep(rows, out, top=top)
    print(f"\nSaved: {out}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="noela", description="NOELA Stack CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo-sniper", help="Run NOELA v2 sniper demo")
    p_crew = sub.add_parser("demo-crew", help="Run multi-agent crew demo")
    p_crew.add_argument("--mode", default="scalping", choices=["scalping", "swing", "meme"])
    sub.add_parser("demo-meme", help="Run Base meme safety demo")
    sub.add_parser("demo-brand", help="Run brand/content demo")
    sub.add_parser("demo-economy", help="Run agent economy demo")
    p_all = sub.add_parser("demo-all", help="Run all demos")
    p_all.add_argument("--mode", default="scalping", choices=["scalping", "swing", "meme"])

    p_fetch = sub.add_parser("fetch", help="Fetch OHLCV (Binance public or synthetic)")
    p_fetch.add_argument("--symbol", default="BTCUSDT")
    p_fetch.add_argument("--interval", default="5m")
    p_fetch.add_argument("--limit", type=int, default=500)
    p_fetch.add_argument("--source", choices=["binance", "synthetic"], default="binance")
    p_fetch.add_argument("--refresh", action="store_true", help="Ignore cache")
    p_fetch.add_argument("--no-cache", action="store_true")
    p_fetch.add_argument("--seed", type=int, default=42)
    p_fetch.add_argument("--start-price", type=float, default=100.0)

    p_bt = sub.add_parser("backtest", help="Run NOELA backtest on OHLCV")
    p_bt.add_argument("--symbol", default="BTCUSDT")
    p_bt.add_argument("--interval", default="5m")
    p_bt.add_argument("--limit", type=int, default=500)
    p_bt.add_argument(
        "--source",
        choices=["binance", "synthetic", "cache"],
        default="binance",
        help="Data source (binance falls back to synthetic on network error)",
    )
    p_bt.add_argument("--warmup", type=int, default=60)
    p_bt.add_argument("--equity", type=float, default=10_000.0)
    p_bt.add_argument("--min-confluence", type=float, default=65.0)
    p_bt.add_argument("--max-positions", type=int, default=1)
    p_bt.add_argument("--cooldown", type=int, default=3)
    p_bt.add_argument("--require-sweep", action="store_true")
    p_bt.add_argument("--refresh", action="store_true")
    p_bt.add_argument("--no-cache", action="store_true")
    p_bt.add_argument("--seed", type=int, default=42)
    p_bt.add_argument("--start-price", type=float, default=100.0)
    p_bt.add_argument("--output", default=None, help="JSON report path")
    p_bt.add_argument("--show-trades", type=int, default=10)

    p_sw = sub.add_parser("sweep", help="Grid search min_confluence / require_sweep / cooldown")
    p_sw.add_argument("--symbol", default="BTCUSDT")
    p_sw.add_argument("--interval", default="15m")
    p_sw.add_argument("--limit", type=int, default=1000)
    p_sw.add_argument("--source", choices=["binance", "synthetic", "cache"], default="cache")
    p_sw.add_argument("--warmup", type=int, default=60)
    p_sw.add_argument("--equity", type=float, default=10_000.0)
    p_sw.add_argument("--min-pf", type=float, default=1.7)
    p_sw.add_argument("--min-trades", type=int, default=3)
    p_sw.add_argument("--top", type=int, default=5)
    p_sw.add_argument("--refresh", action="store_true")
    p_sw.add_argument("--output", default=None)

    args = parser.parse_args(argv)
    {
        "demo-sniper": cmd_demo_sniper,
        "demo-crew": cmd_demo_crew,
        "demo-meme": cmd_demo_meme,
        "demo-brand": cmd_demo_brand,
        "demo-economy": cmd_demo_economy,
        "demo-all": cmd_demo_all,
        "fetch": cmd_fetch,
        "backtest": cmd_backtest,
        "sweep": cmd_sweep,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
