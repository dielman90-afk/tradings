"""Broker-Emulator-Engine mit TradingView-Paritätsregeln.

Semantik (entspricht strategies/trend-pullback-swing.pine + TV-Emulator):

1.  Signal entsteht am Bar-Schluss → Market-Entry füllt an der NÄCHSTEN
    Eröffnung (± Slippage, adverse Richtung).
2.  Schutz-Brackets sind ab der Eröffnung des Fill-Bars aktiv. Bis zum Schluss
    des Fill-Bars gelten die am Signal-Bar geschätzten Level
    (Signal-Close ± StopDistanz); am Schluss des Fill-Bars werden Stop/TP1 auf
    den tatsächlichen Fill-Preis verankert (exakt wie im Pine-Skript).
3.  Intrabar-Pfad: Liegt die Eröffnung näher am Hoch, gilt
    Open→High→Low→Close, sonst Open→Low→High→Close. Der Pfad entscheidet,
    ob Stop oder TP1 zuerst füllt; nach einem TP1-Fill läuft der Pfad weiter
    (der Stop kann den Rest im selben Bar ausstoppen).
4.  Stop-Orders füllen am Stop-Preis, bei Gap jenseits des Stops an der
    Eröffnung — plus Slippage (adverse). Limit-Orders (TP1) füllen am Limit
    oder besser, OHNE Slippage (TV-Semantik: garantierter Preis).
5.  Trailing (Chandelier) und Break-even werden am Bar-SCHLUSS aktualisiert
    und gelten ab dem Folge-Bar; der Stop ratscht nur in Trade-Richtung.
6.  Teilgewinn-Stückzahl = floor(Entry-Stück × Anteil); 0 → TP1 inaktiv.
7.  Zeit-Stop wird am Bar-Schluss geprüft und füllt als Market-Order an der
    nächsten Eröffnung.
8.  Sizing am Signal-Bar: floor(min(Equity×Risiko%/StopDist, Equity×Cap%/Close)),
    Trade entfällt bei < 1 Stück. Equity = realisierte Equity (Einstieg nur
    flat → identisch mit strategy.equity zum Signalzeitpunkt).
9.  Kommission: Prozent vom Ordervolumen je Fill (Entry und jeder Exit).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np
import pandas as pd

from .strategy import TPSParams


@dataclass
class Fill:
    bar: int
    price: float
    qty: int
    reason: str  # "TP1" | "Stop" | "ZeitStop"


@dataclass
class Trade:
    symbol: str
    direction: int                 # +1 Long, -1 Short
    signal_bar: int
    entry_bar: int
    entry_price: float
    qty: int
    stop_dist: float               # 1R in Preis (vom Signal-Bar fixiert)
    exits: List[Fill] = field(default_factory=list)
    commission_paid: float = 0.0
    mfe_r: float = 0.0             # max. favorable excursion in R
    mae_r: float = 0.0             # max. adverse excursion in R (negativ)

    @property
    def exit_bar(self) -> int:
        return self.exits[-1].bar

    @property
    def bars_held(self) -> int:
        return self.exit_bar - self.entry_bar

    @property
    def pnl(self) -> float:
        gross = sum((f.price - self.entry_price) * f.qty * self.direction for f in self.exits)
        return gross - self.commission_paid

    @property
    def risk_money(self) -> float:
        return self.stop_dist * self.qty

    @property
    def pnl_r(self) -> float:
        return self.pnl / self.risk_money if self.risk_money > 0 else 0.0


@dataclass
class BacktestResult:
    symbol: str
    trades: List[Trade]
    equity: pd.Series              # Mark-to-Market je Bar (adverses Extrem)
    skipped_signals: int           # Signale, die an qty<1 scheiterten
    final_equity: float


@dataclass
class _Position:
    direction: int
    qty_left: int
    qty_initial: int
    entry_price: float
    stop: float
    tp1: Optional[float]
    tp1_qty: int
    stop_dist: float
    entry_bar: int
    anchored: bool = False
    hh: float = float("nan")
    ll: float = float("nan")


def run_symbol(
    signals: pd.DataFrame,
    p: TPSParams,
    symbol: str = "?",
    initial_capital: float = 50_000.0,
    commission_pct: float = 0.1,
    slippage_ticks: int = 2,
    tick_size: float = 0.01,
) -> BacktestResult:
    """Backtest über einen Symbol-DataFrame aus strategy.compute_signals()."""
    o = signals["open"].to_numpy(dtype=float)
    h = signals["high"].to_numpy(dtype=float)
    l = signals["low"].to_numpy(dtype=float)
    c = signals["close"].to_numpy(dtype=float)
    sig_l = signals["sig_long"].to_numpy(dtype=bool)
    sig_s = signals["sig_short"].to_numpy(dtype=bool)
    atr = signals["atr"].to_numpy(dtype=float)
    n = len(signals)

    slip = slippage_ticks * tick_size
    comm = commission_pct / 100.0

    cash = initial_capital
    pos: Optional[_Position] = None
    trade: Optional[Trade] = None
    pending_entry: Optional[dict] = None
    pending_close = False
    skipped = 0
    trades: List[Trade] = []
    equity = np.full(n, np.nan)

    def pay_commission(price: float, qty: int) -> float:
        return abs(price * qty) * comm

    def record_exit(bar: int, price: float, qty: int, reason: str) -> None:
        nonlocal cash, pos, trade
        fee = pay_commission(price, qty)
        cash += (price - trade.entry_price) * qty * pos.direction - fee
        trade.commission_paid += fee
        trade.exits.append(Fill(bar, price, qty, reason))
        pos.qty_left -= qty

    def close_trade() -> None:
        nonlocal pos, trade
        trades.append(trade)
        pos = None
        trade = None

    for i in range(n):
        # ---- 1) Entry-Fill an der Eröffnung -------------------------------
        if pending_entry is not None:
            d = pending_entry["direction"]
            # adverse Slippage: Long zahlt mehr, Short erlöst weniger — geclampt
            # auf die Bar-Range (kein Fill außerhalb von High/Low)
            price = min(o[i] + slip * d, h[i]) if d > 0 else max(o[i] + slip * d, l[i])
            qty = pending_entry["qty"]
            fee = pay_commission(price, qty)
            cash -= fee
            tp1_qty = math.floor(qty * p.part_tp_pct / 100.0) if p.use_partial_tp else 0
            pos = _Position(
                direction=d,
                qty_left=qty,
                qty_initial=qty,
                entry_price=price,
                stop=pending_entry["stop_est"],
                tp1=pending_entry["tp1_est"] if (p.use_partial_tp and tp1_qty >= 1) else None,
                tp1_qty=tp1_qty,
                stop_dist=pending_entry["stop_dist"],
                entry_bar=i,
            )
            trade = Trade(
                symbol=symbol,
                direction=d,
                signal_bar=pending_entry["signal_bar"],
                entry_bar=i,
                entry_price=price,
                qty=qty,
                stop_dist=pending_entry["stop_dist"],
                commission_paid=fee,
            )
            pending_entry = None

        # ---- 2) Zeit-Stop-Market-Order füllt an der Eröffnung -------------
        if pending_close and pos is not None:
            price = o[i] - slip * pos.direction
            price = max(price, l[i]) if pos.direction > 0 else min(price, h[i])
            record_exit(i, price, pos.qty_left, "ZeitStop")
            close_trade()
        pending_close = False

        # ---- 3) Brackets über den Intrabar-Pfad ---------------------------
        if pos is not None:
            _eval_brackets(i, o, h, l, pos, trade, slip, record_exit)
            if pos is not None and pos.qty_left == 0:
                close_trade()

        # ---- 4) Bar-Schluss: Verankern / Trailing / Break-even / Zeit-Stop -
        if pos is not None:
            d = pos.direction
            if not pos.anchored:
                # Schluss des Fill-Bars: Level auf den Fill-Preis verankern
                pos.stop = pos.entry_price - pos.stop_dist * d
                if pos.tp1 is not None:
                    pos.tp1 = pos.entry_price + p.part_tp_r * pos.stop_dist * d
                pos.hh = h[i]
                pos.ll = l[i]
                pos.anchored = True
            else:
                pos.hh = max(pos.hh, h[i])
                pos.ll = min(pos.ll, l[i])
                if d > 0:
                    new_stop = max(pos.stop, pos.hh - p.chand_mult * atr[i])
                    if p.use_break_even and h[i] >= pos.entry_price + pos.stop_dist:
                        new_stop = max(new_stop, pos.entry_price)
                else:
                    new_stop = min(pos.stop, pos.ll + p.chand_mult * atr[i])
                    if p.use_break_even and l[i] <= pos.entry_price - pos.stop_dist:
                        new_stop = min(new_stop, pos.entry_price)
                pos.stop = new_stop
            # Excursions in R (auf Basis Fill-Preis, für Diagnose)
            if pos.stop_dist > 0:
                if d > 0:
                    trade.mfe_r = max(trade.mfe_r, (h[i] - pos.entry_price) / pos.stop_dist)
                    trade.mae_r = min(trade.mae_r, (l[i] - pos.entry_price) / pos.stop_dist)
                else:
                    trade.mfe_r = max(trade.mfe_r, (pos.entry_price - l[i]) / pos.stop_dist)
                    trade.mae_r = min(trade.mae_r, (pos.entry_price - h[i]) / pos.stop_dist)
            if p.use_time_stop and (i - pos.entry_bar) >= p.time_stop_bars:
                pending_close = True

        # ---- 5) Signal am Bar-Schluss (nur flat, kein Pending) ------------
        if pos is None and pending_entry is None and not pending_close:
            direction = 1 if sig_l[i] else (-1 if sig_s[i] else 0)
            if direction != 0:
                stop_dist = p.atr_mult * atr[i]
                if stop_dist > 0 and not math.isnan(stop_dist):
                    risk_qty = cash * (p.risk_pct / 100.0) / stop_dist
                    cap_qty = cash * (p.max_pos_pct / 100.0) / c[i]
                    qty = math.floor(min(risk_qty, cap_qty))
                    if qty >= 1:
                        pending_entry = {
                            "direction": direction,
                            "qty": qty,
                            "stop_dist": stop_dist,
                            "stop_est": c[i] - stop_dist * direction,
                            "tp1_est": c[i] + p.part_tp_r * stop_dist * direction,
                            "signal_bar": i,
                        }
                    else:
                        skipped += 1

        # ---- 6) Equity (adverses Bar-Extrem) für Drawdown ------------------
        if pos is not None:
            adverse = l[i] if pos.direction > 0 else h[i]
            equity[i] = cash + (adverse - pos.entry_price) * pos.qty_left * pos.direction
        else:
            equity[i] = cash

    return BacktestResult(
        symbol=symbol,
        trades=trades,
        equity=pd.Series(equity, index=signals.index),
        skipped_signals=skipped,
        final_equity=cash,
    )


def _eval_brackets(i, o, h, l, pos, trade, slip, record_exit) -> None:
    """Stop/TP1 eines Bars in TV-Emulator-Reihenfolge ausführen."""
    d = pos.direction

    def stop_hit_at_open() -> bool:
        return o[i] <= pos.stop if d > 0 else o[i] >= pos.stop

    def tp_hit_at_open() -> bool:
        return pos.tp1 is not None and (o[i] >= pos.tp1 if d > 0 else o[i] <= pos.tp1)

    def fill_stop(price_base: float) -> None:
        price = price_base - slip * d
        price = max(price, l[i]) if d > 0 else min(price, h[i])  # Clamp an Bar-Range
        record_exit(i, price, pos.qty_left, "Stop")

    def fill_tp() -> None:
        # Limit: am Limit oder besser, ohne Slippage
        price = max(o[i], pos.tp1) if d > 0 else min(o[i], pos.tp1)
        qty = min(pos.tp1_qty, pos.qty_left)
        record_exit(i, price, qty, "TP1")
        pos.tp1 = None

    # Gap an der Eröffnung
    if stop_hit_at_open():
        fill_stop(o[i])
        return
    if tp_hit_at_open():
        fill_tp()
        if pos.qty_left == 0:
            return

    # Intrabar-Pfad: Eröffnung näher am Hoch → Open→High→Low→Close
    high_first = (h[i] - o[i]) <= (o[i] - l[i])
    segments = ["H", "L"] if high_first else ["L", "H"]
    for seg in segments:
        if pos.qty_left == 0:
            return
        if seg == "H":
            if d > 0 and pos.tp1 is not None and h[i] >= pos.tp1:
                fill_tp()
            elif d < 0 and h[i] >= pos.stop:
                fill_stop(pos.stop)
                return
        else:  # "L"
            if d > 0 and l[i] <= pos.stop:
                fill_stop(pos.stop)
                return
            elif d < 0 and pos.tp1 is not None and l[i] <= pos.tp1:
                fill_tp()
