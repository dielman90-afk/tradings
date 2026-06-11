"""Kennzahlen und Seitwärts-Diagnose (Regime-Attribution)."""

from __future__ import annotations

from typing import Iterable, List, Optional

import numpy as np
import pandas as pd

from .engine import BacktestResult, Trade

# Diagnose-Definition "Seitwärtsmarkt" am Signal-Bar (fix, wird NICHT optimiert,
# damit die Diagnose unabhängig von den Filter-Sweeps bleibt):
CHOP_ADX_BELOW = 20.0


def trades_frame(results: Iterable[BacktestResult], signals_by_symbol: dict) -> pd.DataFrame:
    """Alle Trades als DataFrame inkl. Regime am Signal-Bar."""
    rows = []
    for res in results:
        sig = signals_by_symbol[res.symbol]
        idx = sig.index
        adx = sig["adx"].to_numpy()
        chop = sig["chop"].to_numpy()
        for t in res.trades:
            rows.append(
                {
                    "symbol": t.symbol,
                    "direction": "Long" if t.direction > 0 else "Short",
                    "signal_date": idx[t.signal_bar],
                    "entry_date": idx[t.entry_bar],
                    "exit_date": idx[t.exit_bar],
                    "entry_price": t.entry_price,
                    "qty": t.qty,
                    "stop_dist": t.stop_dist,
                    "bars_held": t.bars_held,
                    "pnl": t.pnl,
                    "pnl_r": t.pnl_r,
                    "mfe_r": t.mfe_r,
                    "mae_r": t.mae_r,
                    "exit_reason": t.exits[-1].reason,
                    "adx_at_signal": adx[t.signal_bar],
                    "chop_at_signal": chop[t.signal_bar],
                    "sideways": bool(adx[t.signal_bar] < CHOP_ADX_BELOW),
                }
            )
    if not rows:
        return pd.DataFrame(
            columns=[
                "symbol", "direction", "signal_date", "entry_date", "exit_date",
                "entry_price", "qty", "stop_dist", "bars_held", "pnl", "pnl_r",
                "mfe_r", "mae_r", "exit_reason", "adx_at_signal", "chop_at_signal",
                "sideways",
            ]
        )
    return pd.DataFrame(rows).sort_values("entry_date").reset_index(drop=True)


def summarize(trades: pd.DataFrame, equity: Optional[pd.Series] = None) -> dict:
    """Aggregierte Kennzahlen über eine Trade-Menge."""
    nt = len(trades)
    if nt == 0:
        return {
            "trades": 0, "pf": np.nan, "win_pct": np.nan, "expectancy_r": np.nan,
            "sum_r": 0.0, "avg_bars": np.nan, "max_dd_pct": np.nan,
            "sideways_trades": 0, "sideways_sum_r": 0.0,
        }
    wins = trades.loc[trades["pnl"] > 0, "pnl"].sum()
    losses = -trades.loc[trades["pnl"] <= 0, "pnl"].sum()
    pf = wins / losses if losses > 0 else np.inf
    side = trades[trades["sideways"]]
    out = {
        "trades": nt,
        "pf": pf,
        "win_pct": 100.0 * (trades["pnl"] > 0).mean(),
        "expectancy_r": trades["pnl_r"].mean(),
        "sum_r": trades["pnl_r"].sum(),
        "avg_bars": trades["bars_held"].mean(),
        "max_dd_pct": max_drawdown_pct(equity) if equity is not None else np.nan,
        "sideways_trades": len(side),
        "sideways_sum_r": side["pnl_r"].sum(),
    }
    return out


def max_drawdown_pct(equity: pd.Series) -> float:
    eq = equity.dropna()
    if eq.empty:
        return np.nan
    peak = eq.cummax()
    dd = (eq - peak) / peak
    return float(-dd.min() * 100.0)


def regime_attribution(trades: pd.DataFrame) -> pd.DataFrame:
    """PnL-Zuordnung nach Marktregime am Signal-Bar (Seitwärts vs. Trend)."""
    if trades.empty:
        return pd.DataFrame()
    rows = []
    for label, group in trades.groupby(trades["sideways"].map({True: "Seitwärts (ADX<20)", False: "Trend (ADX≥20)"})):
        s = summarize(group)
        rows.append(
            {
                "Regime": label,
                "Trades": s["trades"],
                "Anteil %": 100.0 * s["trades"] / len(trades),
                "PF": s["pf"],
                "Win %": s["win_pct"],
                "Expectancy R": s["expectancy_r"],
                "Summe R": s["sum_r"],
            }
        )
    return pd.DataFrame(rows)


def split_is_oos(trades: pd.DataFrame, split_date: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """In-Sample (< split) / Out-of-Sample (>= split) nach Entry-Datum."""
    if trades.empty:
        return trades, trades
    ts = pd.Timestamp(split_date)
    return trades[trades["entry_date"] < ts], trades[trades["entry_date"] >= ts]
