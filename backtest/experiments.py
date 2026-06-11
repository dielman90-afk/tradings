"""Experiment-Harness: Baseline, Filter-Sweeps, Leitplanken, Auswahl.

Leitplanken gegen Overfitting (siehe docs/strategie-handbuch.md Abschnitt 5):
- EIN Parametersatz für die gesamte Symbol-Matrix (keine Einzeloptimierung)
- Mindest-Tradezahl aggregiert
- Out-of-Sample-PF >= 70 % des In-Sample-PF
- Plateau-Regel: Nachbarwerte eines Sweeps müssen ähnlich gut sein
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as dat
from . import metrics as met
from .engine import run_symbol
from .strategy import TPSParams, compute_signals

SPLIT_DATE = "2022-01-01"          # In-Sample < Split <= Out-of-Sample
MIN_TRADES_TOTAL = 200             # aggregiert über die Matrix (Gesamtzeitraum)
OOS_PF_FRACTION = 0.70             # OOS-PF muss >= 70 % des IS-PF sein
COMMISSION_PCT = 0.1
SLIPPAGE_TICKS = 2
INITIAL_CAPITAL = 50_000.0


@dataclass
class VariantResult:
    name: str
    family: str
    params: TPSParams
    trades: pd.DataFrame
    total: dict
    is_: dict
    oos: dict

    def row(self) -> dict:
        return {
            "Variante": self.name,
            "Familie": self.family,
            "Trades": self.total["trades"],
            "PF": self.total["pf"],
            "Win%": self.total["win_pct"],
            "ExpR": self.total["expectancy_r"],
            "SummeR": self.total["sum_r"],
            "Seitw.Trades": self.total["sideways_trades"],
            "Seitw.SummeR": self.total["sideways_sum_r"],
            "IS_PF": self.is_["pf"],
            "IS_ExpR": self.is_["expectancy_r"],
            "OOS_PF": self.oos["pf"],
            "OOS_ExpR": self.oos["expectancy_r"],
            "OOS_Trades": self.oos["trades"],
        }


def run_matrix(params: TPSParams, market_data: Dict[str, pd.DataFrame], name: str = "", family: str = "") -> VariantResult:
    """Backtest aller Symbole mit EINEM Parametersatz."""
    results, signals_by_symbol, per_symbol = [], {}, []
    for key, df in market_data.items():
        sig = compute_signals(df, params)
        signals_by_symbol[key] = sig
        res = run_symbol(
            sig, params, symbol=key,
            initial_capital=INITIAL_CAPITAL,
            commission_pct=COMMISSION_PCT,
            slippage_ticks=SLIPPAGE_TICKS,
            tick_size=dat.SYMBOLS[key].tick if key in dat.SYMBOLS else 0.01,
        )
        results.append(res)
        per_symbol.append((key, res))
    trades = met.trades_frame(results, signals_by_symbol)
    is_t, oos_t = met.split_is_oos(trades, SPLIT_DATE)
    vr = VariantResult(
        name=name, family=family, params=params,
        trades=trades,
        total=met.summarize(trades),
        is_=met.summarize(is_t),
        oos=met.summarize(oos_t),
    )
    vr.per_symbol = {k: r for k, r in per_symbol}  # type: ignore[attr-defined]
    vr.signals = signals_by_symbol                  # type: ignore[attr-defined]
    return vr


def per_symbol_table(vr: VariantResult) -> pd.DataFrame:
    rows = []
    for key, res in vr.per_symbol.items():  # type: ignore[attr-defined]
        t = vr.trades[vr.trades["symbol"] == key]
        s = met.summarize(t, res.equity)
        rows.append(
            {
                "Symbol": dat.SYMBOLS[key].tv if key in dat.SYMBOLS else key,
                "Markt": dat.SYMBOLS[key].market if key in dat.SYMBOLS else "?",
                "Trades": s["trades"],
                "PF": s["pf"],
                "Win%": s["win_pct"],
                "ExpR": s["expectancy_r"],
                "MaxDD%": s["max_dd_pct"],
                "Verworfen(qty<1)": res.skipped_signals,
            }
        )
    return pd.DataFrame(rows)


def sweep_variants(base: TPSParams) -> List[tuple[str, str, TPSParams]]:
    """(Name, Familie, Params) aller Einzel-Filter-Kandidaten."""
    v: List[tuple[str, str, TPSParams]] = []
    for x in (17.5, 20.0, 22.5, 25.0):
        v.append((f"ADX-Schwelle {x:g}", "adx_min", replace(base, adx_min=x)))
    for k in (3, 5):
        v.append((f"ADX steigend (k={k})", "adx_rising", replace(base, adx_rising_bars=k)))
    for k in (10, 20):
        v.append((f"EMA200-Steigung (k={k})", "ema_slope", replace(base, ema_slope_bars=k)))
    for z in (0.5, 1.0, 1.5):
        v.append((f"EMA-Abstand ≥ {z:g}×ATR", "spread", replace(base, min_spread_atr=z)))
    for t in (55.0, 61.8):
        v.append((f"Choppiness < {t:g}", "chop", replace(base, chop_max=t)))
    v.append(("Wochen-Trend-Bestätigung", "weekly", replace(base, weekly_confirm=True)))
    for k in (10, 20):
        v.append((f"Regime-Alter ≥ {k} Bars", "regime_age", replace(base, min_regime_bars=k)))
    return v


def guardrails(vr: VariantResult, baseline: VariantResult) -> dict:
    """Leitplanken-Prüfung einer Variante gegen die Baseline."""
    checks = {
        "min_trades": vr.total["trades"] >= MIN_TRADES_TOTAL,
        "oos_stability": (
            np.isfinite(vr.oos["pf"]) and np.isfinite(vr.is_["pf"])
            and vr.is_["pf"] > 0
            and vr.oos["pf"] >= OOS_PF_FRACTION * vr.is_["pf"]
        ),
        "pf_improves": vr.total["pf"] > baseline.total["pf"],
        "exp_improves": vr.total["expectancy_r"] > baseline.total["expectancy_r"],
        "sideways_damage_reduced": vr.total["sideways_sum_r"] > baseline.total["sideways_sum_r"]
        or vr.total["sideways_trades"] < baseline.total["sideways_trades"],
        "oos_not_negative": vr.oos["expectancy_r"] > 0,
    }
    checks["passed"] = all(checks.values())
    return checks


def plateau_ok(rows: pd.DataFrame, family: str, tolerance: float = 0.35) -> bool:
    """Plateau-Regel: ExpR der Nachbarvarianten einer Familie ähnlich gut.

    Ein einzelner Ausreißer nach oben, dessen Nachbarn >35 % schlechter sind,
    gilt als Kurvenanpassung.
    """
    fam = rows[rows["Familie"] == family].reset_index(drop=True)
    if len(fam) <= 1:
        return True  # Einzelvarianten (z. B. weekly) haben kein Plateau
    exps = fam["ExpR"].to_numpy(dtype=float)
    best = np.nanmax(exps)
    if not np.isfinite(best) or best <= 0:
        return False
    neighbors_close = (exps >= (1 - tolerance) * best).sum() >= 2
    return bool(neighbors_close)
