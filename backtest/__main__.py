"""CLI: python -m backtest <kommando>

Kommandos:
  fetch      Kursdaten der Symbol-Matrix laden und in data/ cachen
  baseline   Baseline-Backtest (v1-Defaults) → results/baseline.md
  sweeps     Filter-Experimente + Auswahl → results/verbesserung-v2.md
  full       fetch + baseline + sweeps
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

from . import data as dat
from . import experiments as exp
from . import report as rep
from .strategy import TPSParams


def cmd_fetch(refresh: bool) -> tuple[dict, list[str]]:
    print("Lade Kursdaten (Stooq → Yahoo-Fallback) …")
    data, failures = dat.fetch_all(refresh=refresh)
    print(f"{len(data)}/{len(dat.SYMBOLS)} Symbole geladen.")
    if failures:
        print("FEHLER:", *failures, sep="\n  - ")
    return data, failures


def cmd_baseline(data: dict, failures: list[str]) -> exp.VariantResult:
    print("Baseline-Backtest (v1-Defaults) …")
    base = exp.run_matrix(TPSParams(), data, name="Baseline v1", family="baseline")
    path = rep.write_baseline_report(base, failures)
    t = base.total
    print(
        f"  Trades {t['trades']} | PF {t['pf']:.2f} | Win {t['win_pct']:.1f}% | "
        f"ExpR {t['expectancy_r']:.3f} | Seitwärts: {t['sideways_trades']} Trades, "
        f"Summe {t['sideways_sum_r']:.1f} R"
    )
    print(f"  Report: {path}")
    return base


def cmd_sweeps(data: dict, base: exp.VariantResult) -> None:
    print("Filter-Sweeps …")
    variants = []
    for name, family, params in exp.sweep_variants(base.params):
        vr = exp.run_matrix(params, data, name=name, family=family)
        variants.append(vr)
        print(f"  {name:32s} Trades {vr.total['trades']:4d} | PF {vr.total['pf']:.2f} | ExpR {vr.total['expectancy_r']:.3f} | OOS-ExpR {vr.oos['expectancy_r']:.3f}")

    rows = pd.DataFrame([v.row() for v in variants])

    # Kandidaten: Leitplanken + Plateau, Ranking nach OOS-Expectancy, PF-Tiebreak
    candidates = []
    for v in variants:
        g = exp.guardrails(v, base)
        if g["passed"] and exp.plateau_ok(rows, v.family):
            candidates.append(v)
    candidates.sort(key=lambda v: (v.oos["expectancy_r"], v.total["pf"]), reverse=True)

    combo_rows = None
    chosen = candidates[0] if candidates else None

    # Kombination: beste zwei unterschiedliche Familien paaren (max. 2 Filter)
    if len(candidates) >= 2:
        seen, top_families = set(), []
        for v in candidates:
            if v.family not in seen:
                top_families.append(v)
                seen.add(v.family)
            if len(top_families) == 2:
                break
        if len(top_families) == 2:
            a, b = top_families
            combo_params = _merge_filters(base.params, a.params, b.params)
            combo = exp.run_matrix(combo_params, data, name=f"Kombi: {a.name} + {b.name}", family="combo")
            g = exp.guardrails(combo, base)
            combo_rows = pd.DataFrame([a.row(), b.row(), combo.row()])
            print(f"  Kombi-Test: {combo.name} → PF {combo.total['pf']:.2f}, OOS-ExpR {combo.oos['expectancy_r']:.3f}, Leitplanken {'OK' if g['passed'] else 'NICHT bestanden'}")
            if g["passed"] and combo.oos["expectancy_r"] > chosen.oos["expectancy_r"] and combo.total["pf"] > chosen.total["pf"]:
                chosen = combo

    checks = exp.guardrails(chosen, base) if chosen else None
    path = rep.write_sweep_report(base, variants, chosen, checks, combo_rows)
    print(f"  Report: {path}")
    if chosen:
        print(f"  GEWÄHLT: {chosen.name}")
    else:
        print("  Keine Variante besteht alle Leitplanken — Defaults bleiben.")


def _merge_filters(base: TPSParams, a: TPSParams, b: TPSParams) -> TPSParams:
    """Vereinigt die vom Default abweichenden Filterfelder zweier Varianten."""
    merged = base
    for variant in (a, b):
        for f in (
            "adx_min", "adx_rising_bars", "ema_slope_bars", "min_spread_atr",
            "chop_max", "weekly_confirm", "min_regime_bars",
        ):
            if getattr(variant, f) != getattr(base, f):
                merged = replace(merged, **{f: getattr(variant, f)})
    return merged


def main() -> int:
    parser = argparse.ArgumentParser(prog="backtest", description=__doc__)
    parser.add_argument("command", choices=["fetch", "baseline", "sweeps", "full"])
    parser.add_argument("--refresh", action="store_true", help="Cache ignorieren, neu laden")
    args = parser.parse_args()

    data, failures = cmd_fetch(args.refresh)
    if args.command == "fetch":
        return 0 if data else 1
    if not data:
        print("Keine Daten verfügbar — Abbruch. Netzwerk-Allowlist prüfen oder data/ befüllen.")
        return 1

    base = cmd_baseline(data, failures)
    if args.command == "baseline":
        return 0
    cmd_sweeps(data, base)
    return 0


if __name__ == "__main__":
    sys.exit(main())
