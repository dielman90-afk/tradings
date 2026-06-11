"""TradingView-Paritäts-Indikatoren.

Formeln entsprechen den Pine-v6-Builtins:
- ta.ema  : EMA mit alpha = 2/(n+1)
- ta.rma  : Wilder-Glättung, alpha = 1/n, Seed = SMA der ersten n Werte
- ta.rsi  : 100 - 100/(1 + RMA(Gewinne)/RMA(Verluste))
- ta.atr  : RMA der True Range (TR am ersten Bar = High - Low)
- ta.dmi  : Wilder +DI/-DI/ADX
- ta.barssince

Seeding-Hinweis: TV seeded RMA mit SMA, EMA mit dem ersten Wert. Differenzen
durch Seeding klingen exponentiell ab; die Strategie verwirft deshalb einen
Warmup-Bereich (siehe strategy.py), wonach die Werte numerisch mit TV
übereinstimmen.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def ema(src: pd.Series, length: int) -> pd.Series:
    """ta.ema: alpha = 2/(n+1), Seed = erster Wert (konvergiert gegen TV)."""
    alpha = 2.0 / (length + 1.0)
    return src.ewm(alpha=alpha, adjust=False).mean()


def rma(src: pd.Series, length: int) -> pd.Series:
    """ta.rma: Wilder-Glättung, Seed = SMA der ersten `length` gültigen Werte."""
    values = src.to_numpy(dtype=float)
    out = np.full(values.shape, np.nan)
    valid = np.where(~np.isnan(values))[0]
    if len(valid) < length:
        return pd.Series(out, index=src.index)
    start = valid[0]
    seed_idx = start + length - 1
    if seed_idx >= len(values):
        return pd.Series(out, index=src.index)
    out[seed_idx] = np.nanmean(values[start : seed_idx + 1])
    alpha = 1.0 / length
    for i in range(seed_idx + 1, len(values)):
        v = values[i]
        prev = out[i - 1]
        out[i] = prev if np.isnan(v) else alpha * v + (1.0 - alpha) * prev
    return pd.Series(out, index=src.index)


def rsi(src: pd.Series, length: int) -> pd.Series:
    """ta.rsi (Wilder)."""
    change = src.diff()
    up = rma(change.clip(lower=0.0), length)
    down = rma((-change).clip(lower=0.0), length)
    out = 100.0 - 100.0 / (1.0 + up / down)
    out = out.where(down != 0.0, 100.0)
    out = out.where((up != 0.0) | (down != 0.0), 50.0)
    return out


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    """ta.tr(true): TR am ersten Bar = High - Low."""
    prev_close = close.shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1
    ).max(axis=1)
    tr.iloc[0] = high.iloc[0] - low.iloc[0]
    return tr


def atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int) -> pd.Series:
    """ta.atr: RMA der True Range."""
    return rma(true_range(high, low, close), length)


def dmi(high: pd.Series, low: pd.Series, close: pd.Series, di_length: int, adx_smoothing: int):
    """ta.dmi → (+DI, -DI, ADX), Wilder-Methode."""
    up = high.diff()
    down = -low.diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=high.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=high.index)
    plus_dm.iloc[0] = 0.0
    minus_dm.iloc[0] = 0.0
    trur = rma(true_range(high, low, close), di_length)
    plus_di = 100.0 * rma(plus_dm, di_length) / trur
    minus_di = 100.0 * rma(minus_dm, di_length) / trur
    di_sum = plus_di + minus_di
    dx = 100.0 * (plus_di - minus_di).abs() / di_sum.where(di_sum != 0.0, np.nan)
    dx = dx.fillna(0.0).where(~(plus_di.isna() | minus_di.isna()), np.nan)
    adx = rma(dx, adx_smoothing)
    return plus_di, minus_di, adx


def barssince(cond: pd.Series) -> pd.Series:
    """ta.barssince: Bars seit letztem True (0 = aktueller Bar), NaN davor."""
    arr = cond.fillna(False).to_numpy(dtype=bool)
    idx = np.arange(len(arr))
    last_true = np.where(arr, idx, -1)
    last_true = np.maximum.accumulate(last_true)
    out = (idx - last_true).astype(float)
    out[last_true < 0] = np.nan
    return pd.Series(out, index=cond.index)


def choppiness(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """Choppiness Index: 100*log10(Sum(TR,n)/(HH(n)-LL(n)))/log10(n).

    > 61,8 gilt als Seitwärtsmarkt, < 38,2 als starker Trend.
    """
    tr_sum = true_range(high, low, close).rolling(length).sum()
    hh = high.rolling(length).max()
    ll = low.rolling(length).min()
    rng = (hh - ll).where(lambda s: s > 0, np.nan)
    return 100.0 * np.log10(tr_sum / rng) / np.log10(length)
