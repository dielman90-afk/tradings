# Trend-Pullback Swing (TPS)

Regelbasierte Swing-Trading-Strategie für **Aktien und Aktienindizes** auf
TradingView (Pine Script v6). Long + Short, Tageschart (auch 4h), manuelle
Ausführung per Alerts, risikobasierte Positionsgrößen (Default 1 % pro Trade).

**Logik in einem Satz:** Nur in bestätigten Trends handeln (EMA-50/200-Regime),
nach einem kurzen RSI-Pullback einsteigen, sobald der Markt die Trendrichtung
wieder aufnimmt — abgesichert durch ATR-Initial-Stop, Chandelier-Trailing und
optionalen Teilgewinn.

## Repo-Struktur

| Datei | Inhalt |
|---|---|
| `strategies/trend-pullback-swing.pine` | Die Strategie (Backtest + Signale + Alerts) |
| `screener/swing-screener.pine` | Watchlist-Scanner: 30 Symbole, ein Sammel-Alert |
| `docs/strategie-handbuch.md` | Regeln, Parameter, Einrichtung, Backtest-Methodik, Grenzen |
| `docs/backtest-protokoll.md` | Template zur systematischen Ergebnis-Erfassung |
| `backtest/` | Python-Backtesting-Engine (repliziert die Pine-Logik 1:1) |
| `tests/` | pytest-Suite: Indikator-Parität + Engine-Semantik + Pipeline |
| `data/`, `results/` | Kurs-Cache und generierte Backtest-Reports |

## Backtesting-Engine (autonomes Testen & Verbessern)

Die Engine bildet die TradingView-Semantik exakt nach (Signal bei Kerzenschluss →
Fill zur nächsten Eröffnung, Broker-Emulator-Intrabar-Pfad, Wilder-Indikatoren,
Teilgewinn-Brackets, Einweg-Trailing — Details in `backtest/engine.py`).

```bash
pip install -r requirements.txt
python -m pytest tests/          # 26 Tests: Parität & Semantik
python -m backtest fetch         # Kursdaten laden (Cache: data/)
python -m backtest baseline      # v1-Backtest → results/baseline.md
python -m backtest full          # fetch + baseline + Filter-Experimente → results/
```

**Voraussetzung Datenzugriff:** In der Netzwerk-Policy der Claude-Code-Umgebung
müssen `stooq.com`, `query1.finance.yahoo.com` und `query2.finance.yahoo.com`
freigeschaltet sein. Alternativ: TradingView-Chartdaten als CSV nach
`data/tradingview/<KEY>.csv` exportieren (z. B. `AAPL.csv`) — diese haben Vorrang
und sind der Gold-Standard für den 1:1-Abgleich mit dem Strategy Tester.

## Quick-Start

1. TradingView → Tageschart eines liquiden Symbols (z. B. `NASDAQ:AAPL`) öffnen.
2. Pine Editor → Inhalt von `strategies/trend-pullback-swing.pine` einfügen →
   *Save* → *Add to chart*.
3. *Eigenschaften*-Tab: Kommission und Slippage an den eigenen Broker anpassen.
4. Inputs setzen: Risiko % (1–2), Shorts ja/nein, Earnings-Filter.
5. Alert anlegen: Bedingung = Strategie → **„Order fills and alert() function calls"**
   (Nachricht ist vorbelegt). Ein Alert je Symbol deckt Signal + Fills + Exits ab.
6. Screener (`screener/swing-screener.pine`) auf einen SPY-Tageschart legen,
   Watchlist eintragen, einen Alert mit **„alert() function calls only"** anlegen.

**Vor dem ersten echten Trade:** Backtest-Pflichtprogramm im
[Strategie-Handbuch](docs/strategie-handbuch.md) (Abschnitt 5) durchlaufen und im
[Backtest-Protokoll](docs/backtest-protokoll.md) dokumentieren.

## Wichtige Hinweise

- Signale entstehen bei Kerzenschluss, ausgeführt wird zur nächsten Eröffnung —
  kein Repainting, Backtest und manuelle Ausführung verhalten sich identisch.
- Die Setup-Logik existiert bewusst doppelt (Strategie + Screener) — Pine kennt
  keine Datei-Imports. Logik-Parameter in beiden Skripten synchron halten.
- Kein Ergebnisversprechen: Backtests sind keine Garantie. Risikohinweis im
  Handbuch lesen; nur mit verkraftbarem Kapital handeln.
