# Addendum: Kombinations-Analyse (2-Filter, max. 2 Familien)

Stand: 2026-06-11, Tagesdaten Yahoo (13/13 Symbole, 4.681–14.231 Bars je Symbol).

Die automatische Pipeline (`python -m backtest sweeps`) testet Kombinationen nur,
wenn mindestens zwei Einzelvarianten Leitplanken **und** Plateau-Regel bestehen.
Da die Plateau-Regel alle Einzelkandidaten blockt (beste Gesamt-Expectancy ≤ 0),
wurden die im Design vorgesehenen 2-Filter-Kombinationen hier manuell gegen
dieselben Leitplanken geprüft.

## Kombinationen der stärksten Familien

| Variante | Trades | PF | ExpR | IS-PF | OOS-PF | OOS-ExpR | Leitplanken |
|---|---|---|---|---|---|---|---|
| ADX 22.5 + ADX steigend k=5 | 509 | 0.98 | −0.005 | 0.98 | 1.00 | −0.023 | ✗ (OOS>0) |
| ADX 22.5 + ADX steigend k=3 | 571 | 1.00 | +0.002 | 0.96 | 1.41 | +0.117 | ✓ |
| ADX 22.5 + Regime-Alter 10 | 1327 | 0.96 | −0.014 | 0.95 | 1.10 | +0.043 | ✓ |
| ADX 22.5 + Spread 1.5×ATR | 1249 | 0.95 | −0.021 | 0.93 | 1.13 | +0.052 | ✓ |
| ADX 25 + ADX steigend k=5 | 358 | 0.94 | −0.034 | 0.95 | 0.82 | −0.072 | ✗ |
| ADX steigend k=5 + Regime-Alter 10 | 1049 | 0.97 | −0.010 | 0.97 | 0.96 | −0.021 | ✗ (OOS>0) |
| ADX steigend k=5 + Spread 1.5×ATR | 1039 | 0.99 | 0.000 | 0.98 | 1.04 | +0.009 | ✓ |

## Plateau-Prüfung des besten Kandidaten (adx_min × adx_rising_bars)

| | k=2 | k=3 | k=4 | k=5 |
|---|---|---|---|---|
| **ADX ≥ 20** | −0.019 / OOS +0.056 | −0.023 / +0.048 | −0.023 / −0.025 | −0.024 / −0.102 |
| **ADX ≥ 22.5** | −0.010 / +0.126 | **+0.002 / +0.117** | −0.005 / +0.046 | −0.005 / −0.023 |
| **ADX ≥ 25** | −0.019 / +0.072 | −0.016 / +0.090 | −0.042 / −0.021 | −0.034 / −0.072 |

(Zellen: Gesamt-ExpR in R / OOS-ExpR in R; OOS hat nur 43–93 Trades je Zelle.)

## Entscheidung: NICHT übernehmen

1. **Kein robustes Plateau.** Die einzige Zelle mit positiver Gesamt-Expectancy
   (22.5/k=3, +0.002 R) ist ein isolierter Ausreißer auf Break-even-Niveau;
   alle Nachbarn sind negativ.
2. **OOS-Werte sind Rauschen.** 43–93 OOS-Trades je Zelle; das Vorzeichen kippt
   zwischen k=3 und k=5. Eine Auswahl nach dem besten OOS-Wert aus 12 Zellen
   ist selbst eine Form von Overfitting.
3. **Ökonomisch irrelevant.** Selbst der beste Kandidat erreicht nach Kosten
   (0,1 % Kommission, 2 Ticks Slippage) nur PF 1.00 — Break-even.

**Konsequenz:** Die Defaults bleiben unverändert. Der wesentliche Befund dieses
Laufs ist negativ und wichtig: TPS v1 hat über die 13-Symbol-Matrix nach Kosten
keinen positiven Erwartungswert (PF 0.93, ExpR −0.034 R über 2.609 Trades,
IS wie OOS). Die Strategie sollte in dieser Form **nicht live gehandelt**
werden. Sinnvolle nächste Schritte wären strukturelle Änderungen (Exit-Logik,
Einstiegs-Timing, Kostenmodell je Markt prüfen) statt weiterer Filter-Sweeps —
Filter verkleinern nur die Stichprobe einer Edge, die bisher nicht nachweisbar
ist.
