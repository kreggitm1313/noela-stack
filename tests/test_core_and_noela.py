import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages"))

from core.scoring import weighted_score
from core.types import FactorScore, MarketContext, Side, Signal, Timeframe
from noela_v2.confluence import ConfluenceScorer
from noela_v2.liquidity import Candle, LiquiditySweepDetector
from noela_v2.risk_manager import RiskConfig, RiskManager
from noela_v2.rule_engine import Rule, RuleEngine
from base_meme.filters import SafetyFilter, TokenSnapshot
from agent_economy.market import AgentMarket


def test_weighted_score():
    factors = [
        FactorScore(name="a", score=100, weight=1, reason="ok"),
        FactorScore(name="b", score=0, weight=1, reason="bad"),
    ]
    s, reasons = weighted_score(factors)
    assert s == 50
    assert len(reasons) == 2


def test_rule_engine():
    engine = RuleEngine(
        [
            Rule(
                id="rsi_ok",
                description="RSI under 70",
                field="extras.rsi",
                op="lte",
                value=70,
                weight=1.0,
            )
        ]
    )
    ctx = MarketContext(symbol="X", price=1.0, extras={"rsi": 55})
    results = engine.evaluate(ctx)
    assert results[0].passed
    assert engine.summary(results)["passed"] == 1


def test_risk_manager_sizes():
    rm = RiskManager(RiskConfig(account_equity=10_000, risk_per_trade_pct=1.0, min_confluence=50))
    sig = Signal(
        symbol="BTC",
        side=Side.LONG,
        confidence=80,
        entry=100.0,
        stop_loss=99.0,
        take_profits=[102.0],
    )
    d = rm.evaluate(sig)
    assert d.approved
    assert d.position_size_units > 0
    assert d.risk_usd > 0
    assert len(d.partial_targets) == 3


def test_risk_daily_loss_blocks():
    rm = RiskManager(RiskConfig(account_equity=10_000, max_daily_loss_pct=2.0, min_confluence=50))
    rm.state.realized_pnl_today = -250  # 2.5% > 2%
    sig = Signal(symbol="BTC", side=Side.LONG, confidence=90, entry=100, stop_loss=99, take_profits=[102])
    d = rm.evaluate(sig)
    assert not d.approved
    assert d.max_daily_loss_hit


def test_confluence_tradeable():
    scorer = ConfluenceScorer(min_tradeable=50)
    ctx = MarketContext(
        symbol="ETH",
        price=2000,
        timeframe=Timeframe.M5,
        extras={
            "htf_bias": "bullish",
            "structure": "bullish_bos",
            "volume_ratio": 1.5,
            "session": "ny",
            "rsi": 55,
            "liquidity_state": "sweep_reclaim",
        },
    )
    res = scorer.score(ctx, Side.LONG)
    assert res.score > 50
    assert res.grade in {"S", "A", "B", "C", "D", "F"}


def test_liquidity_detector_runs():
    det = LiquiditySweepDetector()
    candles = [
        Candle(100 + i * 0.05, 100 + i * 0.05 + 0.3, 100 + i * 0.05 - 0.2, 100 + i * 0.05 + 0.1, 1000)
        for i in range(20)
    ]
    candles.append(Candle(101, 101.2, 99.5, 100.9, 2500))
    ev = det.detect(candles)
    assert ev is not None
    assert 0 <= ev.confidence <= 100


def test_meme_safety_labels():
    f = SafetyFilter()
    good = TokenSnapshot(
        address="0x1",
        symbol="GOOD",
        liquidity_usd=50_000,
        liquidity_locked=True,
        lock_days=90,
        renounced=True,
        buy_tax_pct=0,
        sell_tax_pct=0,
        top10_holder_pct=20,
        team_wallet_pct=1,
        contract_verified=True,
        holder_count=500,
    )
    bad = TokenSnapshot(
        address="0x2",
        symbol="BAD",
        liquidity_usd=1000,
        liquidity_locked=False,
        buy_tax_pct=20,
        sell_tax_pct=20,
        top10_holder_pct=90,
        team_wallet_pct=40,
        team_wallets_flagged=True,
        honeypot=True,
    )
    rg = f.evaluate(good)
    rb = f.evaluate(bad)
    assert rg.score > rb.score
    assert "Avoid" in rb.label.value or "High" in rb.label.value


def test_agent_market_hire_and_settle():
    m = AgentMarket()
    m.register_handler("research", lambda j: {"success": True, "quality": 80})
    job = m.post_job("boss", "research", "test", budget=5)
    m.bid(job.id, "a1", 2)
    m.bid(job.id, "a2", 3)
    m.ledger.ensure("a1").reputation = 60
    m.ledger.ensure("a2").reputation = 90
    m.hire_best(job.id)
    m.run_job(job.id)
    assert job.status.value == "done"
    assert job.assignee is not None
