# Trend-Pullback Swing (TPS) — Strategie-Handbuch

Swing-Strategie für Aktien und Aktienindizes auf TradingView (Pine Script v6).
Primärer Timeframe: **Tageschart** (funktioniert auch auf 4h). Richtung: **Long + Short**.

> **Kernprinzip:** Es gibt keine garantiert profitable Strategie. TPS liefert einen
> statistisch robusten Setup-Typ (Trendfolge + Pullback) mit striktem Risikomanagement.
> „Sicherheit" entsteht durch Positionsgrößen-Disziplin, Stops und Validierung —
> nicht durch die Einstiegslogik allein. Vor dem Live-Einsatz: Backtest-Methodik
> (Abschnitt 6) vollständig durcharbeiten.

---

## 1. Logik & Begründung

**Warum Trendfolge + Pullback?** Aktien und Indizes bilden mittelfristige Trends
(Momentum-Anomalie). Direkt in Stärke zu kaufen erzeugt schlechte Einstiegskurse;
gegen den Trend zu kaufen erzeugt schlechte Trefferquoten. TPS kombiniert beides:
Es handelt **nur in Trendrichtung**, steigt aber **erst nach einem kurzen Rücksetzer**
ein, wenn der Markt die Trendrichtung wieder aufnimmt. Das verbessert das
Chance-Risiko-Verhältnis (Stop kann näher liegen) und filtert Fehlausbrüche.

Die Strategie hat drei Stufen — alle müssen nacheinander erfüllt sein:

| Stufe | Long | Short |
|---|---|---|
| **1. Regime** | `Close > EMA200` und `EMA50 > EMA200` | `Close < EMA200` und `EMA50 < EMA200` |
| **2. Armierung** | `RSI(5) < 35` innerhalb der letzten 5 Bars, Regime seither ununterbrochen intakt | `RSI(5) > 70` innerhalb der letzten 5 Bars, Regime intakt |
| **3. Trigger** | `Close > High[Vortag]` | `Close < Low[Vortag]` |

Zusätzlich: optionaler **ADX(14) > 15**-Filter (Mindest-Trendstärke) und optionaler
**Earnings-Blackout** (keine neuen Einstiege X Tage vor dem Earnings-Termin).
Einstieg nur, wenn keine Position offen ist (`pyramiding = 0`).

**Ablauf eines Trades (Long):**
1. Signal entsteht bei Tagesschluss → Abend-Alert mit geplantem Stop, TP1 und Stückzahl.
2. Order füllt zur nächsten Eröffnung (Backtest und manuelle Ausführung identisch).
3. Initial-Stop = Einstiegskurs (Fill) − 2,5 × ATR(14). Die Stop-Distanz wird am
   Signal-Bar fixiert und definiert **1R**.
4. Teilgewinn (Default an): 50 % der Position bei +2R per Limit.
5. Rest läuft mit Chandelier-Trailing: Stop = höchstes Hoch seit Einstieg − 3 × ATR.
   Der Stop **ratscht nur in Trade-Richtung** (nie zurück). Ab +1R zusätzlich
   mindestens Break-even.
6. Optional Zeit-Stop: Glattstellung nach N Bars.

Shorts laufen exakt gespiegelt. Sie sind bewusst abschaltbar: Bei DE/EU-Einzelaktien
sind Leerverkäufe über viele Broker umständlich/teuer — Shorts dort ggf. deaktivieren
und nur auf Indizes (CFD/Futures/ETF) handeln. Aktienmärkte steigen langfristig;
erwarte auf der Short-Seite weniger und kleinere Gewinne. Sie dient primär der
Performance in Bärenphasen.

---

## 2. Risikomanagement & Positionsgröße

```
Stop-Distanz   = ATR-Faktor × ATR(14)                     (am Signal-Bar fixiert = 1R)
Risiko-Stück   = Equity × Risiko% / Stop-Distanz
Cap-Stück      = Equity × MaxPos% / Kurs
Positionsgröße = floor( min(Risiko-Stück, Cap-Stück) )    (nur ganze Stücke)
```

- **Risiko 1 %** (Default): Ein voller Stop-Out kostet ~1 % des Kapitals. 1–2 % ist
  der vereinbarte Rahmen; mehr als 2 % nur mit nachgewiesener Out-of-Sample-Stabilität.
- **Cap 20 %**: verhindert, dass enge Stops (niedrige Volatilität) riesige Positionen
  erzeugen — Schutz gegen Gap-Risiko über Nacht, das der Stop nicht abdeckt.
- **`floor` + Guard**: Ergibt die Rechnung < 1 Stück (teures Symbol, kleines Konto),
  wird der Trade verworfen und ein Hinweis-Alert gesendet — niemals stillschweigend
  1 Stück gehandelt.
- Equity-Basis wählbar: komplette Equity (Default) oder konservativ nur
  `Startkapital + realisierter Gewinn` (Input „Größe auf realisierter Equity").
- **Wichtig bei mehreren Symbolen parallel:** Die Strategie kennt nur ihr eigenes
  Chart. Wer 5 Positionen gleichzeitig hält, hat 5 × Einzelrisiko offen.
  Portfolio-Limit manuell führen — Empfehlung: max. 4–6 offene Positionen bzw.
  max. ~6 % Gesamtrisiko gleichzeitig.

---

## 3. Parameterreferenz

| Parameter | Default | Wirkung | Tuning-Hinweis |
|---|---|---|---|
| Long/Short erlauben | an/an | Handelsrichtung | Shorts für DE/EU-Einzelaktien ggf. aus |
| EMA schnell / langsam | 50 / 200 | Regime-Definition | Kaum tunen — Standard ist robust; 4h: gleiche Werte |
| ADX-Filter / Minimum | an / 15 | Mindest-Trendstärke | 10–25 testen; höher = weniger Trades |
| RSI-Länge | 5 | Pullback-Sensor | 2–7 sinnvoll; kürzer = mehr Signale |
| RSI-Armierung L / S | 35 / 70 | Pullback-Tiefe | L 25–40, S 60–75; extremer = seltener, dafür bessere Einstiege |
| Armierungs-Fenster | 5 Bars | max. Abstand Pullback → Trigger | 3–10 |
| Risiko pro Trade | 1 % | Verlust bei Stop-Out | 1–2 % (vereinbarter Rahmen) |
| ATR-Länge / Initial-Stop | 14 / 2,5× | Stop-Distanz = 1R | 2,0–3,5; enger = mehr Stop-Outs, größere Positionen |
| Max. Positionsgröße | 20 % | Klumpen-/Gap-Schutz | 10–25 % |
| Chandelier-Faktor | 3,0× | Trailing-Abstand | 2,5–4; enger = früherer Exit, weniger „Luft" |
| Break-even ab 1R | an | Verlustvermeidung nach Anlauf | Aus testen — kostet manchmal Gewinner |
| Teilgewinn | an, 50 % @ 2R | Konsistenz vs. Trendausbeute | Aus = mehr Gesamtrendite, höhere Schwankung. Wirkt erst ab 2 Stück |
| Zeit-Stop | aus, 40 Bars | Kapitalbindung begrenzen | Auf 4h: Bars ≠ Tage beachten |
| Earnings-Blackout | an, 3 Tage | Gap-Schutz vor Zahlen | **Wirkt nur live, nicht im Backtest** (Abschnitt 7) |

**Nicht über Inputs steuerbar** (Pine-Deklarationskonstanten), Anpassung über
*Eigenschaften-Tab der Strategie*: Startkapital (50.000), Kommission (0,1 %),
Slippage (2 Ticks). Richtwerte: US-Broker 0–0,05 %, deutsche Broker/Xetra 0,05–0,15 %,
CFDs Spread statt Kommission → Slippage erhöhen.

---

## 4. Einrichtung in TradingView

**Strategie aufsetzen**
1. Chart des Symbols öffnen, Timeframe **D** (oder 4h).
2. Pine Editor → Inhalt von `strategies/trend-pullback-swing.pine` einfügen →
   *Save* → *Add to chart*. Compile muss fehlerfrei sein.
3. Eigenschaften-Tab: Kommission/Slippage an den eigenen Broker anpassen.
4. Inputs prüfen (Risiko %, Shorts ja/nein, Earnings-Filter).

**Alerts (Essential: 20, Plus: 100 Alerts)**
1. Alert-Dialog öffnen → Bedingung: die Strategie **„Trend-Pullback Swing"** →
   **„Order fills and alert() function calls"**.
2. Nachrichtenfeld: Platzhalter `{{strategy.order.alert_message}}` ist über die
   Annotation im Skript bereits vorausgefüllt — nicht entfernen.
3. Ein Alert pro Symbol-Chart deckt damit ab: Abend-Signal (Kerzenschluss),
   Entry-Fill, TP1, Stop/Trailing, Zeit-Stop.
4. **Nach jeder Input-Änderung den Alert löschen und neu anlegen** — Alerts
   frieren den Stand der Inputs zum Erstellzeitpunkt ein.

**Empfohlene Alert-Aufteilung (Essential, 20 Slots):**
1 × Screener-Alert (gesamte Watchlist) + Strategie-Alerts nur auf Symbolen mit
offener Position oder akutem Setup. So reichen 20 Slots komfortabel.

**Screener aufsetzen**
1. `screener/swing-screener.pine` auf einen **Tageschart eines US-Symbols** legen
   (z. B. AMEX:SPY). Begründung: US-Schluss liegt nach EU-Schluss — beim
   Alert-Zeitpunkt sind alle Tagesbars der gemischten Watchlist bestätigt.
2. Watchlist-Inputs anpassen (30 Slots, leere Slots werden übersprungen,
   ungültige Symbole zeigen „Symbol?" und stoppen den Scan nicht).
3. **Logik-Parameter im Screener müssen mit der Strategie übereinstimmen** —
   sie sind bewusst dupliziert (Pine kann nicht zwischen Dateien importieren).
4. Alert: Bedingung „TPS Swing-Screener" → **„alert() function calls only"** →
   ein Alert für die ganze Watchlist.

**Täglicher Ablauf (Routine):**
Abends nach US-Schluss Screener-Alert/Tabelle prüfen → für Signale den
Symbol-Chart mit der Strategie öffnen → Abend-Alert liefert Stückzahl, geplanten
Stop und TP1 → Order für die nächste Eröffnung beim Broker platzieren
(Market-on-Open oder Limit nahe Schlusskurs) → Stop-Order sofort mitplatzieren →
Trailing-Stop einmal täglich nach Schluss an die rote Stop-Linie der Strategie anpassen.

---

## 5. Backtest-Methodik & Validierung (Pflichtprogramm)

**Schritt 1 — Funktionstest:** Strategie auf NASDAQ:AAPL (D) laden. Trade-Liste
stichprobenartig prüfen: Stop ratscht nur in Trade-Richtung; TP1 schließt exakt
den eingestellten Anteil; keine Margin-Calls (wäre ein Konfigurationsfehler bei
1 % Risiko + 20 % Cap); teure Symbole + kleines Kapital → Trades werden verworfen
statt falsch dimensioniert.

**Schritt 2 — Symbol-Matrix:** Mit **Default-Parametern** (kein Tuning!) über
mindestens 10–15 Symbole aus verschiedenen Töpfen backtesten und in
`docs/backtest-protokoll.md` erfassen:
US-Mega-Caps (AAPL, MSFT, NVDA …), US-Zykliker (CAT, XOM …), DAX-Werte
(SAP, SIE, ALV, BAS …), Indizes/ETFs (SPY, QQQ, DAX-ETF). Zeitraum: so weit wie
Daten reichen, mindestens 8–10 Jahre (inkl. 2018, 2020, 2022 — Bärenphasen!).

**Schritt 3 — Kennzahlen je Symbol** (TradingView *Strategy Tester*):

| Kennzahl | Mindestanforderung | Anmerkung |
|---|---|---|
| Anzahl Trades | ≥ 30, besser ≥ 50 | darunter keine statistische Aussage |
| Profit Factor | ≥ 1,3 über die Matrix | einzelne Ausreißer < 1 sind normal |
| Max. Drawdown | ≤ 15–20 % (bei 1 % Risiko) | tiefer DD ⇒ Risiko senken, nicht Stops weiten |
| Expectancy | > 0,15 R pro Trade | (Ø-Gewinn × Quote − Ø-Verlust × Gegenquote) / 1R |
| Trefferquote | 35–55 % typisch | Trendfolge lebt vom Payoff, nicht von der Quote |

**Schritt 4 — Out-of-Sample:** Parameter nur auf Daten bis z. B. Ende 2021
einstellen (In-Sample), dann unverändert auf 2022–heute (Out-of-Sample) prüfen.
Bricht die Performance dort ein → überoptimiert, zurück auf Defaults.

**Schritt 5 — Plateau-Check gegen Overfitting:** Beim Tunen eines Parameters
(z. B. ATR-Faktor 2,0/2,5/3,0/3,5) müssen **benachbarte Werte ähnlich gut** sein.
Ein einzelner Spitzenwert, der bei ±0,5 zusammenbricht, ist Kurvenanpassung —
nie den Spitzenwert wählen, sondern die Mitte des Plateaus. Niemals je Symbol
einzeln optimieren: **ein Parametersatz für die gesamte Matrix.**

**Schritt 6 — Probelauf:** 4–8 Wochen Signale nur beobachten oder mit
Minimalgröße handeln; Live-Signale gegen Backtest-Verhalten abgleichen.

---

## 6. Bekannte Grenzen (ehrliche Liste)

- **Earnings-Filter wirkt nur live.** TradingView liefert künftige Earnings-Termine
  (`earnings.future_time`), aber keine historischen in den Backtest. Historische
  Ergebnisse enthalten also Trades, die live geblockt würden — die Live-Performance
  kann dadurch leicht abweichen (tendenziell weniger Gap-Ausreißer in beide
  Richtungen). Für Indizes/ETFs und manche EU-Werte gibt es keine Daten → Filter
  bleibt dort still inaktiv (Status-Tabelle zeigt „keine Daten").
- **Indizes werden als Proxy gehandelt.** Backtest auf SPX/DAX ist ein Index ohne
  Kosten; reale Ausführung via ETF (SPY, QQQ, DAX-ETF), CFD oder Future hat
  abweichende Kurse, Spreads und ggf. Finanzierungskosten. Backtest direkt auf dem
  handelbaren Instrument (z. B. AMEX:SPY) ist aussagekräftiger.
- **Zeit-Stop zählt Bars, nicht Tage.** 40 Bars = 40 Handelstage auf D, aber ~8 Tage
  auf 4h (US-Session).
- **Backtest ≠ Realität:** Gaps können hinter den Stop laufen (Stop füllt dann zur
  Eröffnung schlechter), Slippage/Teilausführungen bei illiquiden Werten, Steuern
  und Gebühren des Brokers. Nur liquide Werte handeln (Großwerte, Haupt-Indizes).
- **Eine Strategie-Instanz = ein Symbol.** Portfolio-Risiko (Korrelation! Tech-Werte
  fallen gemeinsam) manuell steuern — siehe Abschnitt 2.
- **Währung:** `currency = NONE` → Backtest läuft in der Notierungswährung des
  Symbols (XETR = EUR, US = USD). Kennzahlen verschiedener Symbole sind in %
  vergleichbar, absolute Beträge nicht.
- **4h-Charts:** EU-Symbole haben weniger 4h-Bars je Tag als US-Symbole;
  Parameter (Armierungs-Fenster, Zeit-Stop) wirken dort entsprechend anders.
- **Erste ~200 Bars** eines Charts liefern keine Signale (EMA200 braucht Vorlauf).

---

## 7. Risikohinweis

Handel mit Aktien, ETFs, CFDs und Derivaten birgt erhebliche Verlustrisiken bis hin
zum Totalverlust. Backtest-Ergebnisse sind keine Garantie für zukünftige Ergebnisse.
Diese Unterlagen sind keine Anlageberatung, sondern ein technisches Werkzeug.
Handle nur mit Kapital, dessen Verlust du verkraften kannst, und beginne mit
kleinen Größen.
