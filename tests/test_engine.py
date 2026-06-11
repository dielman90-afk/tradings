"""Engine-Kernsemantik mit synthetischen Bars (TradingView-Paritätsregeln)."""

import numpy as np
import pandas as pd
import pytest

from backtest.engine import run_symbol
from backtest.strategy import TPSParams

# Test-Defaults: Teilgewinn/BE aus, Chandelier praktisch inaktiv (Faktor 100),
# ATR konstant 2.0 → Stop-Distanz = 2.5 × 2.0 = 5.0
BASE = TPSParams(use_partial_tp=False, use_break_even=False, chand_mult=100.0)


def make_signals(bars, sig_long=(), sig_short=(), atr_value=2.0):
    df = pd.DataFrame(bars, columns=["open", "high", "low", "close"], dtype=float)
    df.index = pd.date_range("2020-01-01", periods=len(df), freq="B")
    df["sig_long"] = False
    df["sig_short"] = False
    for i in sig_long:
        df.iloc[i, df.columns.get_loc("sig_long")] = True
    for i in sig_short:
        df.iloc[i, df.columns.get_loc("sig_short")] = True
    df["atr"] = atr_value
    return df


def run(sig, p=BASE, **kw):
    kw.setdefault("commission_pct", 0.0)
    kw.setdefault("slippage_ticks", 0)
    return run_symbol(sig, p, symbol="TEST", **kw)


FLAT = (100, 101, 99, 100)


def test_entry_fuellt_zur_naechsten_eroeffnung():
    bars = [FLAT, (100, 101, 99, 100), (102, 103, 101, 102.5), FLAT, (100, 101, 90, 95)]
    res = run(make_signals(bars, sig_long=[1]))
    assert len(res.trades) == 1
    t = res.trades[0]
    assert t.signal_bar == 1
    assert t.entry_bar == 2
    assert t.entry_price == pytest.approx(102.0)  # Open des Folge-Bars


def test_positionsgroesse_risiko_und_cap():
    # Risiko: 50000 × 1 % / 5.0 = 100 Stück; Cap 20 % = 10000/100 = 100
    bars = [FLAT, FLAT, FLAT, (100, 101, 90, 95)]
    res = run(make_signals(bars, sig_long=[1]))
    assert res.trades[0].qty == 100
    # Cap bindend: max_pos_pct=10 → 5000/100 = 50 Stück
    res2 = run(make_signals(bars, sig_long=[1]), p=TPSParams(**{**BASE.__dict__, "max_pos_pct": 10.0}))
    assert res2.trades[0].qty == 50


def test_qty_unter_1_wird_verworfen():
    teuer = (100000, 100001, 99999, 100000)
    bars = [teuer, teuer, teuer, teuer]
    res = run(make_signals(bars, sig_long=[1]))
    assert len(res.trades) == 0
    assert res.skipped_signals == 1


def test_geschaetzter_stop_im_fill_bar_aktiv():
    # Signal-Close 100 → Stop-Schätzung 95; Fill-Bar fällt auf 94 → Stop @95 im Entry-Bar
    bars = [FLAT, (100, 100.6, 99.5, 100), (100, 100.5, 94, 94.5)]
    res = run(make_signals(bars, sig_long=[1]))
    t = res.trades[0]
    assert t.exits[0].reason == "Stop"
    assert t.exits[0].price == pytest.approx(95.0)
    assert t.bars_held == 0


def test_stop_wird_am_fill_verankert():
    # Gap-up-Fill bei 102 → verankerter Stop = 97 (nicht 95 vom Signal-Bar)
    bars = [FLAT, (100, 100.6, 99.5, 100), (102, 103, 101.5, 102.5), (102, 102.2, 96.8, 97.5)]
    res = run(make_signals(bars, sig_long=[1]))
    t = res.trades[0]
    assert t.entry_price == pytest.approx(102.0)
    assert t.exits[0].price == pytest.approx(97.0)


def test_gap_durch_stop_fuellt_an_der_eroeffnung():
    bars = [FLAT, (100, 100.6, 99.5, 100), (100, 101, 99, 100.5), (92, 93, 91, 92)]
    res = run(make_signals(bars, sig_long=[1]))
    t = res.trades[0]
    assert t.exits[0].reason == "Stop"
    assert t.exits[0].price == pytest.approx(92.0)  # Open, nicht Stop-Level 95


def test_chandelier_ratsche_nur_in_trade_richtung():
    p = TPSParams(**{**BASE.__dict__, "chand_mult": 1.0})  # Trailing = HH − 2.0
    bars = [
        FLAT,
        (100, 100.6, 99.5, 100),     # Signal
        (100, 101, 99.5, 100.5),     # Fill @100, Anker-Stop 95, HH 101
        (101, 110, 100.5, 109),      # HH 110 → Stop 108
        (109, 109.4, 108.5, 109),    # Retrace: HH bleibt 110 → Stop BLEIBT 108
        (109, 109.5, 107, 107.5),    # Low 107 ≤ 108 → Exit @108
    ]
    res = run(make_signals(bars, sig_long=[1]), p=p)
    t = res.trades[0]
    assert t.exits[0].reason == "Stop"
    assert t.exits[0].price == pytest.approx(108.0)


def test_break_even_ab_1r():
    p = TPSParams(**{**BASE.__dict__, "use_break_even": True})
    bars = [
        FLAT,
        (100, 100.6, 99.5, 100),     # Signal (Close 100)
        (100, 101, 99, 100.5),       # Fill @100, Stop 95
        (101, 105, 100.5, 104),      # High 105 = Entry + 1R → Stop auf 100
        (101, 102, 99, 99.5),        # Low 99 ≤ 100 → Exit @100 (Break-even)
    ]
    res = run(make_signals(bars, sig_long=[1]), p=p)
    assert res.trades[0].exits[0].price == pytest.approx(100.0)
    assert res.trades[0].pnl == pytest.approx(0.0)


def test_teilgewinn_exakte_quote_und_pfad_high_zuerst():
    p = TPSParams(**{**BASE.__dict__, "use_partial_tp": True})
    bars = [
        FLAT,
        (100, 100.6, 99.5, 100),     # Signal → TP1 = 110, Stop 95 (nach Fill @100)
        (100, 101, 99, 100.5),       # Fill @100
        (109, 111, 94, 95),          # Open näher am High → O→H→L: TP1 zuerst, dann Stop
    ]
    res = run(make_signals(bars, sig_long=[1]), p=p)
    t = res.trades[0]
    assert [f.reason for f in t.exits] == ["TP1", "Stop"]
    assert t.exits[0].qty == 50 and t.exits[0].price == pytest.approx(110.0)
    assert t.exits[1].qty == 50 and t.exits[1].price == pytest.approx(95.0)


def test_pfad_low_zuerst_stoppt_alles_vor_tp():
    p = TPSParams(**{**BASE.__dict__, "use_partial_tp": True})
    bars = [
        FLAT,
        (100, 100.6, 99.5, 100),
        (100, 101, 99, 100.5),       # Fill @100
        (96, 111, 94, 110),          # Open näher am Low → O→L→H: Stop zuerst (alles)
    ]
    res = run(make_signals(bars, sig_long=[1]), p=p)
    t = res.trades[0]
    assert [f.reason for f in t.exits] == ["Stop"]
    assert t.exits[0].qty == 100


def test_zeit_stop_schliesst_zur_naechsten_eroeffnung():
    p = TPSParams(**{**BASE.__dict__, "use_time_stop": True, "time_stop_bars": 2})
    bars = [FLAT, (100, 100.6, 99.5, 100), (100, 101, 99, 100.5), FLAT, FLAT, (101, 102, 100.5, 101.5), FLAT]
    res = run(make_signals(bars, sig_long=[1]), p=p)
    t = res.trades[0]
    assert t.exits[0].reason == "ZeitStop"
    assert t.entry_bar == 2
    assert t.exits[0].bar == 5                       # Close-Check bei Bar 4 → Fill Open Bar 5
    assert t.exits[0].price == pytest.approx(101.0)


def test_short_gespiegelt():
    bars = [FLAT, (100, 100.6, 99.5, 100), (100, 101, 99, 100), (104, 106, 103, 105.5)]
    res = run(make_signals(bars, sig_short=[1]))
    t = res.trades[0]
    assert t.direction == -1
    assert t.entry_price == pytest.approx(100.0)
    assert t.exits[0].reason == "Stop"
    assert t.exits[0].price == pytest.approx(105.0)  # Stop = Entry + 5
    assert t.pnl == pytest.approx(-500.0)


def test_slippage_adverse_und_limit_ohne_slippage():
    p = TPSParams(**{**BASE.__dict__, "use_partial_tp": True})
    bars = [
        FLAT,
        (100, 100.6, 99.5, 100),
        (100, 101, 99, 100.5),       # Fill: 100 + 0.02
        (109, 111, 94, 95),          # TP1 @110 ohne Slippage, Stop mit Slippage
    ]
    res = run(make_signals(bars, sig_long=[1]), p=p, slippage_ticks=2, tick_size=0.01)
    t = res.trades[0]
    assert t.entry_price == pytest.approx(100.02)
    tp1, stop = t.exits
    # TP1 ankert am Fill: 100.02 + 2R = 110.02; Limit füllt OHNE Slippage
    assert tp1.price == pytest.approx(110.02)
    # Anker-Stop = Fill − 5 = 95.02 → Fill 95.02 − 0.02 = 95.00
    assert stop.price == pytest.approx(95.0)


def test_kommission_beidseitig():
    bars = [FLAT, (100, 100.6, 99.5, 100), (100, 101, 99, 100.5), (92, 93, 91, 92)]
    res = run(make_signals(bars, sig_long=[1]), commission_pct=0.1)
    t = res.trades[0]
    fee = 100 * 100 * 0.001 + 92 * 100 * 0.001
    assert t.commission_paid == pytest.approx(fee)
    assert t.pnl == pytest.approx((92 - 100) * 100 - fee)


def test_flat_gate_kein_neuer_einstieg_waehrend_position():
    bars = [FLAT, (100, 100.6, 99.5, 100), (100, 101, 99, 100.5), (100, 101, 99.5, 100.6), (100, 101, 90, 91)]
    sig = make_signals(bars, sig_long=[1, 3])        # zweites Signal während Position
    res = run(sig)
    assert len(res.trades) == 1
