# TPS v2 — Filter-Experimente gegen Seitwärts-Fehlsignale

Jede Variante = Baseline + genau EIN zusätzlicher Filter, identischer Parametersatz für die gesamte Symbol-Matrix. IS/OOS-Split: 2022-01-01. Auswahl nur bei bestandenen Leitplanken.

## Ergebnisse aller Varianten

| Variante | Trades | PF | Win% | ExpR | SummeR | Seitw.Trades | Seitw.SummeR | IS_PF | IS_ExpR | OOS_PF | OOS_ExpR | OOS_Trades |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Baseline v1 | 2609 | 0.93 | 36.76 | -0.03 | -87.47 | 904 | -35.93 | 0.93 | -0.03 | 0.93 | -0.03 | 361 |
| ADX-Schwelle 17.5 | 2211 | 0.92 | 37.04 | -0.04 | -88.54 | 487 | -29.57 | 0.92 | -0.04 | 0.94 | -0.03 | 289 |
| ADX-Schwelle 20 | 1777 | 0.93 | 37.42 | -0.03 | -55.62 | 0 | 0.00 | 0.93 | -0.03 | 1.01 | -0.01 | 222 |
| ADX-Schwelle 22.5 | 1381 | 0.95 | 37.51 | -0.02 | -27.34 | 0 | 0.00 | 0.94 | -0.03 | 1.06 | 0.02 | 174 |
| ADX-Schwelle 25 | 1015 | 0.94 | 37.93 | -0.03 | -30.31 | 0 | 0.00 | 0.93 | -0.04 | 0.99 | 0.01 | 127 |
| ADX steigend (k=3) | 1289 | 0.92 | 37.55 | -0.04 | -45.40 | 553 | -25.64 | 0.89 | -0.05 | 1.15 | 0.05 | 176 |
| ADX steigend (k=5) | 1102 | 0.96 | 37.66 | -0.01 | -16.50 | 449 | 2.68 | 0.95 | -0.02 | 1.00 | -0.01 | 155 |
| EMA200-Steigung (k=10) | 2609 | 0.93 | 36.76 | -0.03 | -87.47 | 904 | -35.93 | 0.93 | -0.03 | 0.93 | -0.03 | 361 |
| EMA200-Steigung (k=20) | 2609 | 0.93 | 36.76 | -0.03 | -87.47 | 904 | -35.93 | 0.93 | -0.03 | 0.93 | -0.03 | 361 |
| EMA-Abstand ≥ 0.5×ATR | 2574 | 0.94 | 36.79 | -0.03 | -83.97 | 894 | -27.21 | 0.94 | -0.03 | 0.94 | -0.03 | 356 |
| EMA-Abstand ≥ 1×ATR | 2480 | 0.92 | 36.53 | -0.04 | -98.42 | 856 | -23.07 | 0.92 | -0.04 | 0.95 | -0.03 | 341 |
| EMA-Abstand ≥ 1.5×ATR | 2325 | 0.94 | 36.90 | -0.03 | -62.94 | 800 | -10.26 | 0.95 | -0.03 | 0.93 | -0.04 | 321 |
| Choppiness < 55 | 2195 | 0.89 | 36.17 | -0.05 | -107.62 | 740 | -40.20 | 0.88 | -0.05 | 0.95 | -0.02 | 312 |
| Choppiness < 61.8 | 2551 | 0.91 | 36.61 | -0.04 | -105.89 | 890 | -42.37 | 0.91 | -0.04 | 0.90 | -0.04 | 352 |
| Wochen-Trend-Bestätigung | 2576 | 0.93 | 36.61 | -0.03 | -87.02 | 894 | -35.55 | 0.93 | -0.03 | 0.93 | -0.03 | 359 |
| Regime-Alter ≥ 10 Bars | 2521 | 0.95 | 36.97 | -0.03 | -69.87 | 883 | -30.32 | 0.95 | -0.03 | 0.94 | -0.03 | 349 |
| Regime-Alter ≥ 20 Bars | 2388 | 0.93 | 36.60 | -0.04 | -88.73 | 845 | -29.93 | 0.93 | -0.04 | 0.91 | -0.04 | 332 |

## Leitplanken-Prüfung

| Variante | Trades≥200 | OOS-stabil | PF↑ | ExpR↑ | Seitw.↓ | OOS>0 | BESTANDEN |
|---|---|---|---|---|---|---|---|
| ADX-Schwelle 17.5 | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| ADX-Schwelle 20 | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| ADX-Schwelle 22.5 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| ADX-Schwelle 25 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| ADX steigend (k=3) | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ |
| ADX steigend (k=5) | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| EMA200-Steigung (k=10) | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| EMA200-Steigung (k=20) | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ |
| EMA-Abstand ≥ 0.5×ATR | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| EMA-Abstand ≥ 1×ATR | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| EMA-Abstand ≥ 1.5×ATR | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| Choppiness < 55 | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Choppiness < 61.8 | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Wochen-Trend-Bestätigung | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| Regime-Alter ≥ 10 Bars | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| Regime-Alter ≥ 20 Bars | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |

## Entscheidung

**Keine Variante hat alle Leitplanken bestanden.** Die Pine-Defaults bleiben unverändert (ehrlicher Negativ-Befund — besser kein Filter als ein überoptimierter).