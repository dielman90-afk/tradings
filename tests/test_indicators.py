"""Indikator-Parität: Implementierungen gegen unabhängige Referenz-Loops."""

import numpy as np
import pandas as pd
import pytest

from backtest import indicators as ind


def _series(values):
    return pd.Series(values, index=pd.date_range("2020-01-01", periods=len(values), freq="B"), dtype=float)


def test_rma_seed_ist_sma():
    s = _series([1, 2, 3, 4, 5, 6])
    r = ind.rma(s, 3)
    assert np.isnan(r.iloc[0]) and np.isnan(r.iloc[1])
    assert r.iloc[2] == pytest.approx(2.0)          # SMA(1,2,3)
    assert r.iloc[3] == pytest.approx(4 / 3 + (2 / 3) * 2.0)


def test_rma_referenz_loop():
    rng = np.random.default_rng(7)
    s = _series(rng.normal(100, 5, 300))
    r = ind.rma(s, 14)
    # unabhängige Referenz
    ref = np.full(len(s), np.nan)
    ref[13] = s.iloc[:14].mean()
    for i in range(14, len(s)):
        ref[i] = (s.iloc[i] + 13 * ref[i - 1]) / 14
    np.testing.assert_allclose(r.to_numpy()[13:], ref[13:], rtol=1e-12)


def test_ema_rekursion():
    s = _series([10, 11, 12, 13, 14])
    e = ind.ema(s, 3)
    alpha = 0.5
    ref = 10.0
    for i in range(1, 5):
        ref = alpha * s.iloc[i] + (1 - alpha) * ref
    assert e.iloc[-1] == pytest.approx(ref)


def test_rsi_steigende_serie_ist_100():
    s = _series(np.arange(1, 60, dtype=float))
    r = ind.rsi(s, 5)
    assert r.iloc[-1] == pytest.approx(100.0)


def test_rsi_referenz_loop():
    rng = np.random.default_rng(3)
    s = _series(100 + np.cumsum(rng.normal(0, 1, 400)))
    r = ind.rsi(s, 14).to_numpy()
    # unabhängige Wilder-Referenz
    delta = s.diff().to_numpy()
    up = np.where(delta > 0, delta, 0.0)
    dn = np.where(delta < 0, -delta, 0.0)
    up[0] = dn[0] = np.nan
    avg_up = np.full(len(s), np.nan)
    avg_dn = np.full(len(s), np.nan)
    avg_up[14] = np.nanmean(up[1:15])
    avg_dn[14] = np.nanmean(dn[1:15])
    for i in range(15, len(s)):
        avg_up[i] = (up[i] + 13 * avg_up[i - 1]) / 14
        avg_dn[i] = (dn[i] + 13 * avg_dn[i - 1]) / 14
    ref = 100 - 100 / (1 + avg_up / avg_dn)
    np.testing.assert_allclose(r[14:], ref[14:], rtol=1e-9)


def test_atr_erster_bar_high_minus_low():
    h = _series([12, 13, 14])
    l = _series([10, 11, 12])
    c = _series([11, 12, 13])
    tr = ind.true_range(h, l, c)
    assert tr.iloc[0] == pytest.approx(2.0)
    assert tr.iloc[1] == pytest.approx(max(13 - 11, abs(13 - 11), abs(11 - 11)))


def test_barssince():
    cond = _series([0, 1, 0, 0, 1, 0]).astype(bool)
    b = ind.barssince(cond)
    assert np.isnan(b.iloc[0])
    assert b.iloc[1] == 0
    assert b.iloc[3] == 2
    assert b.iloc[4] == 0
    assert b.iloc[5] == 1


def test_dmi_adx_im_wertebereich():
    rng = np.random.default_rng(11)
    n = 300
    c = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)))
    h = c + rng.uniform(0.1, 1.0, n)
    l = c - rng.uniform(0.1, 1.0, n)
    h.index = l.index = c.index = pd.date_range("2020-01-01", periods=n, freq="B")
    plus, minus, adx = ind.dmi(h, l, c, 14, 14)
    valid = adx.dropna()
    assert len(valid) > 200
    assert ((valid >= 0) & (valid <= 100)).all()


def test_choppiness_wertebereich():
    rng = np.random.default_rng(5)
    n = 200
    c = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=pd.date_range("2020-01-01", periods=n, freq="B"))
    h = c + 0.5
    l = c - 0.5
    chop = ind.choppiness(h, l, c, 14).dropna()
    assert ((chop > 0) & (chop < 100)).all()
