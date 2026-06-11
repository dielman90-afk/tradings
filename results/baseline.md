# TPS Baseline-Backtest (v1-Defaults)

Engine-Lauf über 13 Symbole, Kommission 0.1 %, Slippage 2 Ticks, Startkapital 50,000 je Symbol. Semantik = TradingView (Signal bei Close, Fill zur nächsten Eröffnung; Details engine.py).

## Gesamtergebnis

| Zeitraum | Trades | PF | Win% | ExpR | SummeR | Seitw.Trades | Seitw.SummeR |
|---|---|---|---|---|---|---|---|
| Gesamt | 2609 | 0.93 | 36.76 | -0.03 | -87.47 | 904 | -35.93 |
| In-Sample (< 2022-01-01) | 2248 | 0.93 | 36.61 | -0.03 | -75.08 | 756 | -24.85 |
| Out-of-Sample (≥ 2022-01-01) | 361 | 0.93 | 37.67 | -0.03 | -12.39 | 148 | -11.08 |

## Je Symbol (Gesamtzeitraum)

| Symbol | Markt | Trades | PF | Win% | ExpR | MaxDD% | Verworfen(qty<1) |
|---|---|---|---|---|---|---|---|
| NASDAQ:AAPL | US Tech | 285 | 0.71 | 34.04 | -0.14 | 36.71 | 0 |
| NASDAQ:MSFT | US Tech | 235 | 0.99 | 39.15 | 0.01 | 19.49 | 0 |
| NASDAQ:NVDA | US Tech | 167 | 0.84 | 31.74 | -0.07 | 30.46 | 0 |
| NYSE:CAT | US Zykliker | 305 | 1.34 | 40.98 | 0.13 | 12.19 | 0 |
| NYSE:XOM | US Energie | 277 | 0.80 | 35.38 | -0.08 | 23.96 | 0 |
| NYSE:UNH | US Defensiv | 225 | 1.33 | 42.22 | 0.14 | 11.41 | 0 |
| XETR:SAP | DAX | 157 | 0.63 | 29.30 | -0.17 | 28.69 | 0 |
| XETR:SIE | DAX | 169 | 0.92 | 39.05 | -0.04 | 16.93 | 0 |
| XETR:ALV | DAX | 166 | 0.76 | 34.94 | -0.11 | 18.00 | 0 |
| XETR:BAS | DAX | 145 | 0.74 | 32.41 | -0.12 | 20.67 | 0 |
| AMEX:SPY | Index-ETF US | 207 | 0.88 | 40.10 | -0.03 | 11.15 | 0 |
| NASDAQ:QQQ | Index-ETF US | 164 | 0.94 | 36.59 | -0.02 | 16.11 | 0 |
| XETR:EXS1 | Index-ETF DAX | 107 | 0.78 | 36.45 | -0.07 | 12.36 | 0 |

## Diagnose: Seitwärts-Fehlsignale

Zuordnung jedes Trades zum Marktregime am Signal-Bar (fixe Diagnose-Definition: Seitwärts = ADX(14) < 20, wird nicht optimiert):

| Regime | Trades | Anteil % | PF | Win % | Expectancy R | Summe R |
|---|---|---|---|---|---|---|
| Seitwärts (ADX<20) | 904 | 34.65 | 0.91 | 35.62 | -0.04 | -35.93 |
| Trend (ADX≥20) | 1705 | 65.35 | 0.94 | 37.36 | -0.03 | -51.54 |
