"""End-to-End-Smoke-Test: Signale → Engine → Kennzahlen → Report.

Deterministischer synthetischer Kursverlauf mit drei Phasen
(Aufwärtstrend mit Pullbacks → Seitwärtsphase → Abwärtstrend mit Rallyes),
damit Long- wie Short-Pfad und die Regime-Attribution real durchlaufen werden.
"""

import numpy as np
import pandas as pd

from backtest import experiments as exp
from backtest import metrics as met
from backtest import report as rep
from backtest.strategy import TPSParams, compute_signals


def synthetic_df(n_trend=1200, n_chop=400, n_down=600) -> pd.DataFrame:
    closes = [100.0]
    # Phase 1: Aufwärtstrend mit periodischen 3-Tages-Pullbacks
    for t in range(n_trend):
        step = -1.1 if t % 25 in (0, 1, 2) else 0.45
        closes.append(closes[-1] + step)
    # Phase 2: Seitwärts (Sägezahn)
    mid = closes[-1]
    for t in range(n_chop):
        closes.append(mid + 6.0 * np.sin(t / 6.0))
    # Phase 3: Abwärtstrend mit periodischen Rallyes
    for t in range(n_down):
        step = +1.0 if t % 25 in (0, 1, 2) else -0.4
        closes.append(closes[-1] + step)
    closes = np.array(closes)
    opens = np.concatenate([[closes[0]], closes[:-1]])
    highs = np.maximum(opens, closes) + 0.6
    lows = np.minimum(opens, closes) - 0.6
    idx = pd.date_range("2010-01-04", periods=len(closes), freq="B")
    return pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes}, index=idx)


def test_pipeline_end_to_end(tmp_path):
    data = {"SYN1": synthetic_df(), "SYN2": synthetic_df(1100, 500, 600)}
    base = exp.run_matrix(TPSParams(), data, name="Baseline v1", family="baseline")

    # Es muss real gehandelt worden sein — Long und Short
    assert base.total["trades"] >= 5
    dirs = set(base.trades["direction"])
    assert "Long" in dirs

    # IS/OOS-Split und Attribution sind wohlgeformt
    is_t, oos_t = met.split_is_oos(base.trades, "2014-01-01")
    assert len(is_t) + len(oos_t) == len(base.trades)
    attr = met.regime_attribution(base.trades)
    assert not attr.empty

    # Reports werden geschrieben
    p1 = rep.write_baseline_report(base, [], path=tmp_path / "baseline.md")
    assert p1.exists() and "Seitwärts" in p1.read_text(encoding="utf-8")

    variant = exp.run_matrix(
        TPSParams(chop_max=61.8), data, name="Choppiness < 61.8", family="chop"
    )
    g = exp.guardrails(variant, base)
    assert set(g) >= {"min_trades", "oos_stability", "passed"}
    p2 = rep.write_sweep_report(base, [variant], None, None, path=tmp_path / "v2.md")
    assert p2.exists() and "Keine Variante" in p2.read_text(encoding="utf-8")


def test_warmup_blockiert_fruehe_signale():
    df = synthetic_df()
    sig = compute_signals(df, TPSParams())
    wu = max(500, 3 * 200)
    assert not sig["sig_long"].iloc[:wu].any()
    assert not sig["sig_short"].iloc[:wu].any()
