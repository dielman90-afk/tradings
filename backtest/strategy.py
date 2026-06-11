"""TPS-Signallogik — 1:1-Abbild von strategies/trend-pullback-swing.pine.

`TPSParams` spiegelt die Pine-Inputs (gleiche Defaults!). Zusätzlich enthält
es die v2-Filterkandidaten gegen Seitwärts-Fehlsignale — Default = aus,
damit das Basisverhalten exakt v1 entspricht.

Nicht repliziert: der Earnings-Blackout (wirkt in TV nur live, nie auf
Backtest-Historie — Parität ist also gegeben, wenn er hier fehlt).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

import numpy as np
import pandas as pd

from . import indicators as ind


@dataclass(frozen=True)
class TPSParams:
    # --- Handelsrichtung ---
    allow_long: bool = True
    allow_short: bool = True
    # --- Regime-Filter ---
    ema_fast_len: int = 50
    ema_slow_len: int = 200
    use_adx: bool = True
    adx_len: int = 14
    adx_min: float = 15.0
    # --- Setup & Trigger ---
    rsi_len: int = 5
    rsi_arm_long: float = 35.0
    rsi_arm_short: float = 70.0
    arm_window: int = 5
    # --- Risiko & Positionsgröße ---
    risk_pct: float = 1.0
    atr_len: int = 14
    atr_mult: float = 2.5
    max_pos_pct: float = 20.0
    # --- Exits ---
    chand_mult: float = 3.0
    use_break_even: bool = True
    use_partial_tp: bool = True
    part_tp_r: float = 2.0
    part_tp_pct: float = 50.0
    use_time_stop: bool = False
    time_stop_bars: int = 40
    # --- v2-Filterkandidaten (0/aus = v1-Verhalten) ---
    adx_rising_bars: int = 0       # ADX > ADX[k]
    ema_slope_bars: int = 0        # Long: EMA200 > EMA200[k]; Short gespiegelt
    min_spread_atr: float = 0.0    # |EMA50-EMA200| >= z*ATR
    chop_len: int = 14
    chop_max: float = 0.0          # Choppiness < Schwelle
    weekly_confirm: bool = False   # Close vs. EMA der VORWOCHE (kein Lookahead)
    weekly_ema_len: int = 30
    min_regime_bars: int = 0       # Regime seit >= N Bars intakt


def warmup_bars(p: TPSParams) -> int:
    """Signale erst nach Abklingen der Seeding-Differenzen zu TradingView."""
    return max(500, 3 * p.ema_slow_len)


def compute_signals(df: pd.DataFrame, p: TPSParams) -> pd.DataFrame:
    """Berechnet Signal- und Diagnose-Spalten.

    Erwartet df mit Spalten open/high/low/close (DatetimeIndex aufsteigend).
    Liefert df + Spalten: sig_long, sig_short, atr (Signal-ATR für Sizing/Stop),
    adx, chop (Diagnose), regime_long/short.
    """
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]

    ema_fast = ind.ema(c, p.ema_fast_len)
    ema_slow = ind.ema(c, p.ema_slow_len)
    rsi = ind.rsi(c, p.rsi_len)
    atr = ind.atr(h, l, c, p.atr_len)
    _, _, adx = ind.dmi(h, l, c, p.adx_len, p.adx_len)
    chop = ind.choppiness(h, l, c, p.chop_len)

    regime_long = (c > ema_slow) & (ema_fast > ema_slow)
    regime_short = (c < ema_slow) & (ema_fast < ema_slow)
    adx_ok = (~pd.Series(p.use_adx, index=df.index)) | (adx > p.adx_min)

    bs_oversold = ind.barssince(rsi < p.rsi_arm_long)
    bs_overbought = ind.barssince(rsi > p.rsi_arm_short)
    bs_reg_l_break = ind.barssince(~regime_long)
    bs_reg_s_break = ind.barssince(~regime_short)

    # Armiert = Pullback im Fenster UND Regime seither ununterbrochen intakt
    armed_long = (
        regime_long
        & bs_oversold.notna()
        & (bs_oversold <= p.arm_window)
        & (bs_reg_l_break.isna() | (bs_reg_l_break > bs_oversold))
    )
    armed_short = (
        regime_short
        & bs_overbought.notna()
        & (bs_overbought <= p.arm_window)
        & (bs_reg_s_break.isna() | (bs_reg_s_break > bs_overbought))
    )

    sig_long = armed_long & adx_ok & (c > h.shift(1))
    sig_short = armed_short & adx_ok & (c < l.shift(1))

    # ---------------- v2-Filterkandidaten ----------------
    if p.adx_rising_bars > 0:
        rising = adx > adx.shift(p.adx_rising_bars)
        sig_long &= rising
        sig_short &= rising
    if p.ema_slope_bars > 0:
        sig_long &= ema_slow > ema_slow.shift(p.ema_slope_bars)
        sig_short &= ema_slow < ema_slow.shift(p.ema_slope_bars)
    if p.min_spread_atr > 0:
        spread_ok = (ema_fast - ema_slow).abs() >= p.min_spread_atr * atr
        sig_long &= spread_ok
        sig_short &= spread_ok
    if p.chop_max > 0:
        sig_long &= chop < p.chop_max
        sig_short &= chop < p.chop_max
    if p.weekly_confirm:
        w_ema_prev = _weekly_ema_prev(c, p.weekly_ema_len)
        sig_long &= c > w_ema_prev
        sig_short &= c < w_ema_prev
    if p.min_regime_bars > 0:
        sig_long &= bs_reg_l_break.isna() | (bs_reg_l_break >= p.min_regime_bars)
        sig_short &= bs_reg_s_break.isna() | (bs_reg_s_break >= p.min_regime_bars)

    if not p.allow_long:
        sig_long &= False
    if not p.allow_short:
        sig_short &= False

    # Warmup: Indikator-Seeding abklingen lassen (Parität zu TV) + NaN-Schutz
    wu = warmup_bars(p)
    mask = pd.Series(np.arange(len(df)) >= wu, index=df.index)
    mask &= atr.notna() & adx.notna()
    sig_long &= mask
    sig_short &= mask

    out = df.copy()
    out["sig_long"] = sig_long.fillna(False)
    out["sig_short"] = sig_short.fillna(False)
    out["atr"] = atr
    out["adx"] = adx
    out["chop"] = chop
    out["regime_long"] = regime_long
    out["regime_short"] = regime_short
    return out


def _weekly_ema_prev(close: pd.Series, length: int) -> pd.Series:
    """EMA auf Wochenschluss der jeweils LETZTEN abgeschlossenen Woche.

    Entspricht dem repaint-freien Pine-Muster
    request.security(sym, "W", ema[1], lookahead_on): kein Blick in die
    laufende Woche.
    """
    weekly_close = close.resample("W-FRI").last().dropna()
    w_ema = ind.ema(weekly_close, length).shift(1)
    return w_ema.reindex(close.index, method="ffill")
