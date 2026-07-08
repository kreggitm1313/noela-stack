import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages"))

from data_feed.cache import CandleCache
from data_feed.features import FeatureEngine
from data_feed.models import OHLCV
from data_feed.synthetic import SyntheticFeed
from backtest.engine import BacktestConfig, BacktestEngine
from backtest.metrics import compute_metrics
from backtest.portfolio import Portfolio
from backtest.report import result_to_dict
from core.types import Side
from datetime import datetime, timezone


def test_synthetic_feed_length():
    bars = SyntheticFeed(seed=1).fetch_ohlcv("TEST", "5m", limit=120)
    assert len(bars) == 120
    assert bars[0].ts < bars[-1].ts
    assert bars[-1].close > 0


def test_feature_engine_context():
    bars = SyntheticFeed(seed=2).fetch_ohlcv(limit=100)
    eng = FeatureEngine()
    ctx = eng.to_context("BTCUSDT", "5m", bars)
    assert ctx.price == bars[-1].close
    assert ctx.atr and ctx.atr > 0
    assert "rsi" in ctx.extras
    assert ctx.extras["session"] in {
        "asia",
        "london",
        "london_ny_overlap",
        "ny",
        "off",
        "unknown",
    }


def test_candle_cache_roundtrip(tmp_path):
    bars = SyntheticFeed(seed=3).fetch_ohlcv(limit=30)
    cache = CandleCache(tmp_path)
    cache.save("ETHUSDT", "15m", bars)
    loaded = cache.load("ETHUSDT", "15m")
    assert loaded is not None
    assert len(loaded) == 30
    assert abs(loaded[-1].close - bars[-1].close) < 1e-9


def test_portfolio_long_partial_and_stop():
    pf = Portfolio(10_000)
    ts = datetime(2024, 1, 1, tzinfo=timezone.utc)
    t = pf.open_trade(
        symbol="X",
        side=Side.LONG,
        entry_price=100,
        entry_ts=ts,
        stop_loss=99,
        take_profits=[101, 102],
        size_units=10,
        risk_usd=10,
        confluence=70,
        partial_fracs=[0.5, 0.5],
    )
    pf.close_units(t, 101, ts, 5, "tp1")
    assert t.remaining_units == 5
    assert t.realized_pnl > 0
    pf.close_units(t, 99, ts, 5, "stop_loss")
    assert t.status == "closed"
    assert len(pf.closed_trades) == 1


def test_backtest_runs_synthetic():
    bars = SyntheticFeed(seed=7).fetch_ohlcv("BTCUSDT", "5m", limit=250, start_price=50_000)
    cfg = BacktestConfig(
        symbol="BTCUSDT",
        interval="5m",
        warmup=50,
        starting_equity=10_000,
        min_confluence=55,
        cooldown_bars=2,
        config_dir=ROOT / "configs",
    )
    result = BacktestEngine(cfg).run(bars)
    assert result.bars == 250
    assert result.metrics.starting_equity == 10_000
    d = result_to_dict(result)
    assert "metrics" in d
    assert "trades" in d
    # should produce a readable summary
    assert "Backtest" in result.summary()


def test_metrics_empty_trades():
    m = compute_metrics(10_000, [], [], ending_equity=10_000)
    assert m.trades == 0
    assert m.win_rate == 0
