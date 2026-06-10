# TPS Backtest-Protokoll

Systematische Erfassung der Backtest-Ergebnisse. Je Testlauf: Parameter-Snapshot
ausfüllen, dann die Symbol-Matrix mit **identischen Parametern** durchtesten.
Methodik und Mindestanforderungen: siehe `strategie-handbuch.md`, Abschnitt 5.

---

## Testlauf 1

### Parameter-Snapshot

| Einstellung | Wert |
|---|---|
| Datum des Tests | |
| Timeframe | D |
| Risiko pro Trade (%) | 1,0 |
| ATR-Faktor Initial-Stop | 2,5 |
| Chandelier-Faktor | 3,0 |
| Teilgewinn | an, 50 % @ 2R |
| Break-even ab 1R | an |
| ADX-Filter | an, min. 15 |
| Shorts erlaubt | |
| Zeit-Stop | aus |
| Kommission / Slippage | 0,1 % / 2 Ticks |
| Startkapital | 50.000 |
| Sonstige Abweichungen | — |

### Ergebnisse In-Sample (z. B. bis 31.12.2021)

| Symbol | Markt | Zeitraum | Trades | PF | Win % | Max DD % | Expectancy (R) | Bemerkung |
|---|---|---|---|---|---|---|---|---|
| NASDAQ:AAPL | US Tech | | | | | | | |
| NASDAQ:MSFT | US Tech | | | | | | | |
| NASDAQ:NVDA | US Tech | | | | | | | |
| NYSE:CAT | US Zykliker | | | | | | | |
| NYSE:XOM | US Energie | | | | | | | |
| NYSE:UNH | US Defensiv | | | | | | | |
| XETR:SAP | DAX | | | | | | | |
| XETR:SIE | DAX | | | | | | | |
| XETR:ALV | DAX | | | | | | | |
| XETR:BAS | DAX | | | | | | | |
| AMEX:SPY | Index-ETF US | | | | | | | |
| NASDAQ:QQQ | Index-ETF US | | | | | | | |
| XETR:EXS1 | Index-ETF DAX | | | | | | | |

### Ergebnisse Out-of-Sample (z. B. 01.01.2022 – heute, Parameter unverändert!)

| Symbol | Zeitraum | Trades | PF | Win % | Max DD % | Expectancy (R) | vs. In-Sample |
|---|---|---|---|---|---|---|---|
| NASDAQ:AAPL | | | | | | | |
| XETR:SAP | | | | | | | |
| AMEX:SPY | | | | | | | |
| … | | | | | | | |

### Fazit Testlauf 1

- Matrix-PF gesamt: ______ (Ziel ≥ 1,3)
- Symbole mit PF < 1: ______ von ______
- Out-of-Sample stabil? ja / nein
- Entscheidung (verwerfen / weiter beobachten / Probelauf): ______

---

## Kennzahlen-Kurzreferenz

- **PF (Profit Factor):** Bruttogewinn / Bruttoverlust. < 1 = Verluststrategie.
- **Expectancy (R):** durchschnittlicher Gewinn pro Trade in Vielfachen des
  Initial-Risikos. `(Win% × Ø-Gewinn_R) − (Loss% × Ø-Verlust_R)`.
- **Max DD:** größter Equity-Rückgang von Hoch zu Tief. Bei 1 % Risiko/Trade sind
  > 20 % DD ein Warnsignal (zu viele korrelierte Trades oder Defekt).
- **Trades ≥ 30:** darunter ist jedes Ergebnis statistisch wertlos.

> **Plateau-Regel:** Wird ein Parameter angepasst, benachbarte Werte mittesten und
> dokumentieren. Nur Werte aus stabilen Plateaus übernehmen — nie den Einzel-Spitzenwert.
