"""Datenlayer: Kursdaten holen, cachen, laden.

Quellen (in dieser Reihenfolge):
1. Cache  : data/<symbol>.csv (committet — der Container ist ephemer)
2. Stooq  : https://stooq.com/q/d/l/?s=<ticker>&i=d   (CSV, ohne Key)
3. Yahoo  : https://query1.finance.yahoo.com/v8/finance/chart/<ticker>
            (Split-adjustiert, Dividenden NICHT adjustiert → entspricht der
            TradingView-Chart-Default-Einstellung)
4. data/tradingview/<kurzname>.csv — manuelle TradingView-Exporte (Gold-
   Standard für Paritätsabgleich)

Beide Hosts müssen in der Netzwerk-Policy der Umgebung freigeschaltet sein
(stooq.com, query1/query2.finance.yahoo.com), sonst liefert der Fetch eine
klare Fehlermeldung.

Hinweis Datenkonventionen: Stooq und Yahoo können sich in der Dividenden-
Adjustierung unterscheiden. Für die Strategie (Indikatoren auf derselben
Serie, relative Logik) ist das unkritisch; für den 1:1-Abgleich mit einem
TradingView-Backtest den TradingView-Export verwenden.
"""

from __future__ import annotations

import io
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
TV_DIR = DATA_DIR / "tradingview"

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"


@dataclass(frozen=True)
class SymbolInfo:
    tv: str           # TradingView-Symbol (Doku/Reports)
    stooq: str        # Stooq-Ticker
    yahoo: str        # Yahoo-Ticker
    market: str       # Klassifikation für Reports
    tick: float = 0.01


# Matrix aus docs/strategie-handbuch.md Abschnitt 5
SYMBOLS: Dict[str, SymbolInfo] = {
    "AAPL": SymbolInfo("NASDAQ:AAPL", "aapl.us", "AAPL", "US Tech"),
    "MSFT": SymbolInfo("NASDAQ:MSFT", "msft.us", "MSFT", "US Tech"),
    "NVDA": SymbolInfo("NASDAQ:NVDA", "nvda.us", "NVDA", "US Tech"),
    "CAT":  SymbolInfo("NYSE:CAT",  "cat.us",  "CAT",  "US Zykliker"),
    "XOM":  SymbolInfo("NYSE:XOM",  "xom.us",  "XOM",  "US Energie"),
    "UNH":  SymbolInfo("NYSE:UNH",  "unh.us",  "UNH",  "US Defensiv"),
    "SAP":  SymbolInfo("XETR:SAP",  "sap.de",  "SAP.DE",  "DAX"),
    "SIE":  SymbolInfo("XETR:SIE",  "sie.de",  "SIE.DE",  "DAX"),
    "ALV":  SymbolInfo("XETR:ALV",  "alv.de",  "ALV.DE",  "DAX"),
    "BAS":  SymbolInfo("XETR:BAS",  "bas.de",  "BAS.DE",  "DAX"),
    "SPY":  SymbolInfo("AMEX:SPY",  "spy.us",  "SPY",  "Index-ETF US"),
    "QQQ":  SymbolInfo("NASDAQ:QQQ", "qqq.us", "QQQ",  "Index-ETF US"),
    "EXS1": SymbolInfo("XETR:EXS1", "exs1.de", "EXS1.DE", "Index-ETF DAX"),
}


class DataUnavailable(RuntimeError):
    pass


def _assert_daily(df: pd.DataFrame, origin: str) -> pd.DataFrame:
    """Wehrt Wochen-/Monats-Bars ab, die als Tagesdaten durchrutschen würden."""
    if len(df) >= 30:
        median_gap = df.index.to_series().diff().median()
        if median_gap > pd.Timedelta(days=4):
            raise DataUnavailable(
                f"{origin}: Bar-Abstand {median_gap} — keine Tagesdaten"
            )
    return df


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: c.lower() for c in df.columns})
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()
    df = df[["open", "high", "low", "close"]].astype(float).dropna()
    df = df[~df.index.duplicated(keep="last")]
    # Defekte Zeilen (z. B. High < Low) raus
    ok = (df["high"] >= df["low"]) & (df["high"] >= df[["open", "close"]].max(axis=1) - 1e-9) & (df["low"] <= df[["open", "close"]].min(axis=1) + 1e-9)
    return df[ok]


def fetch_stooq(ticker: str, session: requests.Session) -> pd.DataFrame:
    url = f"https://stooq.com/q/d/l/?s={ticker}&i=d"
    r = session.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    text = r.text.strip()
    if not text.lower().startswith("date") or len(text.splitlines()) < 100:
        raise DataUnavailable(f"Stooq lieferte keine brauchbaren Daten für {ticker}")
    df = pd.read_csv(io.StringIO(text))
    return _normalize(df)


def fetch_yahoo(ticker: str, session: requests.Session) -> pd.DataFrame:
    # period1/period2 statt range=max: Yahoo stuft bei range=max die
    # Granularität herab (liefert 3-Monats-Bars trotz interval=1d).
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    r = session.get(
        url,
        params={
            "period1": 0,
            "period2": int(time.time()),
            "interval": "1d",
            "events": "history",
        },
        timeout=30,
        headers={"User-Agent": USER_AGENT},
    )
    r.raise_for_status()
    js = r.json()
    result = js["chart"]["result"][0]
    granularity = result.get("meta", {}).get("dataGranularity")
    if granularity != "1d":
        raise DataUnavailable(f"Yahoo lieferte Granularität {granularity!r} statt '1d' für {ticker}")
    quote = result["indicators"]["quote"][0]
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(result["timestamp"], unit="s").normalize(),
            "open": quote["open"],
            "high": quote["high"],
            "low": quote["low"],
            "close": quote["close"],
        }
    )
    return _normalize(df)


def load_tradingview_export(key: str) -> Optional[pd.DataFrame]:
    """TradingView-Chart-Export (CSV mit Spalte 'time') aus data/tradingview/."""
    path = TV_DIR / f"{key}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    df = df.rename(columns={c: c.lower() for c in df.columns})
    if "time" in df.columns:
        df["date"] = pd.to_datetime(df["time"], unit="s", errors="coerce")
        if df["date"].isna().all():
            df["date"] = pd.to_datetime(df["time"])
    return _normalize(df)


def load_symbol(key: str, refresh: bool = False, session: Optional[requests.Session] = None) -> pd.DataFrame:
    """Lädt ein Symbol: TV-Export > Cache > Stooq > Yahoo."""
    info = SYMBOLS[key]
    tv = load_tradingview_export(key)
    if tv is not None and not refresh:
        return tv
    cache = DATA_DIR / f"{key}.csv"
    if cache.exists() and not refresh:
        return _assert_daily(_normalize(pd.read_csv(cache)), f"Cache {key}")

    session = session or requests.Session()
    errors = []
    for name, fn, ticker in (("Stooq", fetch_stooq, info.stooq), ("Yahoo", fetch_yahoo, info.yahoo)):
        try:
            df = _assert_daily(fn(ticker, session), f"{name} {ticker}")
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            df.reset_index().rename(columns={"date": "Date"}).to_csv(cache, index=False)
            return df
        except Exception as exc:  # noqa: BLE001 - Quelle für Fehlermeldung sammeln
            errors.append(f"{name}({ticker}): {type(exc).__name__}: {exc}")
        time.sleep(0.4)
    raise DataUnavailable(
        f"{key}: keine Datenquelle erreichbar. "
        f"Netzwerk-Allowlist prüfen (stooq.com, query1/query2.finance.yahoo.com). "
        f"Details: {' | '.join(errors)}"
    )


def fetch_all(refresh: bool = False) -> tuple[dict, list[str]]:
    """Alle Matrix-Symbole laden. Liefert (daten, fehlermeldungen)."""
    session = requests.Session()
    data, failures = {}, []
    for key in SYMBOLS:
        try:
            df = load_symbol(key, refresh=refresh, session=session)
            data[key] = df
            print(f"  {key:5s} {len(df):6d} Bars  {df.index[0].date()} → {df.index[-1].date()}")
        except DataUnavailable as exc:
            failures.append(str(exc))
            print(f"  {key:5s} FEHLER: {exc}")
    return data, failures
