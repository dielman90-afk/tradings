"""Report-Generierung: deutsche Markdown-Reports + CSV nach results/."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd

from . import experiments as exp
from . import metrics as met

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def _fmt(x, digits=2) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "—"
    if isinstance(x, float):
        return f"{x:.{digits}f}"
    return str(x)


def _md_table(df: pd.DataFrame, float_digits=2) -> str:
    if df.empty:
        return "_keine Daten_"
    header = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join(["---"] * len(df.columns)) + "|"
    lines = [header, sep]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(_fmt(v, float_digits) for v in row) + " |")
    return "\n".join(lines)


def write_baseline_report(vr: exp.VariantResult, failures: List[str], path: Optional[Path] = None) -> Path:
    path = path or RESULTS_DIR / "baseline.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    out_dir = path.parent

    per_sym = exp.per_symbol_table(vr)
    attribution = met.regime_attribution(vr.trades)
    is_t, oos_t = met.split_is_oos(vr.trades, exp.SPLIT_DATE)

    overview = pd.DataFrame(
        [
            {"Zeitraum": "Gesamt", **_metrics_row(vr.total)},
            {"Zeitraum": f"In-Sample (< {exp.SPLIT_DATE})", **_metrics_row(met.summarize(is_t))},
            {"Zeitraum": f"Out-of-Sample (≥ {exp.SPLIT_DATE})", **_metrics_row(met.summarize(oos_t))},
        ]
    )

    lines = [
        "# TPS Baseline-Backtest (v1-Defaults)",
        "",
        f"Engine-Lauf über {len(vr.per_symbol)} Symbole, Kommission {exp.COMMISSION_PCT} %, "
        f"Slippage {exp.SLIPPAGE_TICKS} Ticks, Startkapital {exp.INITIAL_CAPITAL:,.0f} je Symbol. "
        "Semantik = TradingView (Signal bei Close, Fill zur nächsten Eröffnung; Details engine.py).",
        "",
        "## Gesamtergebnis",
        "",
        _md_table(overview),
        "",
        "## Je Symbol (Gesamtzeitraum)",
        "",
        _md_table(per_sym),
        "",
        "## Diagnose: Seitwärts-Fehlsignale",
        "",
        "Zuordnung jedes Trades zum Marktregime am Signal-Bar "
        f"(fixe Diagnose-Definition: Seitwärts = ADX(14) < {met.CHOP_ADX_BELOW:g}, wird nicht optimiert):",
        "",
        _md_table(attribution),
        "",
    ]
    if failures:
        lines += ["## Daten-Probleme", ""] + [f"- {f}" for f in failures] + [""]

    path.write_text("\n".join(lines), encoding="utf-8")
    vr.trades.to_csv(out_dir / "baseline_trades.csv", index=False)
    per_sym.to_csv(out_dir / "baseline_je_symbol.csv", index=False)
    return path


def write_sweep_report(
    baseline: exp.VariantResult,
    variants: List[exp.VariantResult],
    chosen: Optional[exp.VariantResult],
    chosen_checks: Optional[dict],
    combo_rows: Optional[pd.DataFrame] = None,
    path: Optional[Path] = None,
) -> Path:
    path = path or RESULTS_DIR / "verbesserung-v2.md"
    path.parent.mkdir(parents=True, exist_ok=True)

    rows = pd.DataFrame([baseline.row()] + [v.row() for v in variants])
    rows.to_csv(path.parent / "sweeps.csv", index=False)

    guard_rows = []
    for v in variants:
        g = exp.guardrails(v, baseline)
        guard_rows.append(
            {
                "Variante": v.name,
                "Trades≥200": "✓" if g["min_trades"] else "✗",
                "OOS-stabil": "✓" if g["oos_stability"] else "✗",
                "PF↑": "✓" if g["pf_improves"] else "✗",
                "ExpR↑": "✓" if g["exp_improves"] else "✗",
                "Seitw.↓": "✓" if g["sideways_damage_reduced"] else "✗",
                "OOS>0": "✓" if g["oos_not_negative"] else "✗",
                "BESTANDEN": "✓" if g["passed"] else "✗",
            }
        )

    lines = [
        "# TPS v2 — Filter-Experimente gegen Seitwärts-Fehlsignale",
        "",
        "Jede Variante = Baseline + genau EIN zusätzlicher Filter, identischer "
        "Parametersatz für die gesamte Symbol-Matrix. "
        f"IS/OOS-Split: {exp.SPLIT_DATE}. Auswahl nur bei bestandenen Leitplanken.",
        "",
        "## Ergebnisse aller Varianten",
        "",
        _md_table(rows.drop(columns=["Familie"])),
        "",
        "## Leitplanken-Prüfung",
        "",
        _md_table(pd.DataFrame(guard_rows)),
        "",
    ]
    if combo_rows is not None and not combo_rows.empty:
        lines += ["## Kombinations-Test (beste Familien gepaart)", "", _md_table(combo_rows), ""]

    if chosen is not None:
        attribution = met.regime_attribution(chosen.trades)
        lines += [
            "## Entscheidung",
            "",
            f"**Gewählt: {chosen.name}** — Begründung siehe Leitplanken-Tabelle "
            "(alle Kriterien erfüllt, Plateau stabil).",
            "",
            "Regime-Attribution der gewählten Variante:",
            "",
            _md_table(attribution),
            "",
            "Diese Konfiguration wird als v2-Default in die Pine-Skripte übernommen "
            "(alter Zustand per Input-Toggle erreichbar).",
        ]
    else:
        lines += [
            "## Entscheidung",
            "",
            "**Keine Variante hat alle Leitplanken bestanden.** Die Pine-Defaults "
            "bleiben unverändert (ehrlicher Negativ-Befund — besser kein Filter "
            "als ein überoptimierter).",
        ]

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _metrics_row(s: dict) -> dict:
    return {
        "Trades": s["trades"],
        "PF": s["pf"],
        "Win%": s["win_pct"],
        "ExpR": s["expectancy_r"],
        "SummeR": s["sum_r"],
        "Seitw.Trades": s["sideways_trades"],
        "Seitw.SummeR": s["sideways_sum_r"],
    }
