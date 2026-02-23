#!/usr/bin/env python3
"""
Real-time Forex Analyzer

Fetches live-ish forex data from Yahoo Finance, computes core technical indicators,
and generates explained entry signals.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import pandas as pd

try:
    import yfinance as yf
except ImportError:
    yf = None


@dataclass
class IndicatorSnapshot:
    price: float
    ema_fast: float
    ema_slow: float
    rsi: float
    macd: float
    macd_signal: float
    atr: float
    support: float
    resistance: float
    timestamp: datetime


@dataclass
class SignalResult:
    signal: str
    confidence: float
    entry: float
    stop_loss: float
    take_profit: float
    explanations: List[str]


class ForexAnalyzer:
    """Forex analyzer capable of generating explained trading signals."""

    def __init__(
        self,
        symbol: str,
        interval: str = "1m",
        lookback: str = "2d",
        ema_fast_len: int = 9,
        ema_slow_len: int = 21,
        rsi_len: int = 14,
        atr_len: int = 14,
    ) -> None:
        self.symbol = symbol
        self.interval = interval
        self.lookback = lookback
        self.ema_fast_len = ema_fast_len
        self.ema_slow_len = ema_slow_len
        self.rsi_len = rsi_len
        self.atr_len = atr_len

    def fetch_market_data(self) -> pd.DataFrame:
        if yf is None:
            raise RuntimeError(
                "Missing dependency: yfinance. Install with `pip install -r requirements.txt`."
            )

        frame = yf.download(
            tickers=self.symbol,
            period=self.lookback,
            interval=self.interval,
            auto_adjust=False,
            progress=False,
            threads=False,
        )

        if frame.empty:
            raise RuntimeError(
                f"No data returned for {self.symbol}. Check symbol/market availability."
            )

        # yfinance may return multi-index columns for multiple tickers.
        if isinstance(frame.columns, pd.MultiIndex):
            frame.columns = frame.columns.get_level_values(0)

        required = {"Open", "High", "Low", "Close"}
        missing = required.difference(frame.columns)
        if missing:
            raise RuntimeError(f"Data missing required columns: {sorted(missing)}")

        return frame.dropna().copy()

    @staticmethod
    def _ema(series: pd.Series, length: int) -> pd.Series:
        return series.ewm(span=length, adjust=False).mean()

    @staticmethod
    def _rsi(series: pd.Series, length: int = 14) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / length, min_periods=length, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / length, min_periods=length, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, 1e-10)
        return 100 - (100 / (1 + rs))

    @staticmethod
    def _macd(series: pd.Series) -> Tuple[pd.Series, pd.Series]:
        ema_12 = series.ewm(span=12, adjust=False).mean()
        ema_26 = series.ewm(span=26, adjust=False).mean()
        macd = ema_12 - ema_26
        signal = macd.ewm(span=9, adjust=False).mean()
        return macd, signal

    @staticmethod
    def _atr(df: pd.DataFrame, length: int = 14) -> pd.Series:
        high_low = df["High"] - df["Low"]
        high_close = (df["High"] - df["Close"].shift(1)).abs()
        low_close = (df["Low"] - df["Close"].shift(1)).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return true_range.ewm(alpha=1 / length, min_periods=length, adjust=False).mean()

    def compute_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        frame = df.copy()
        frame["EMA_FAST"] = self._ema(frame["Close"], self.ema_fast_len)
        frame["EMA_SLOW"] = self._ema(frame["Close"], self.ema_slow_len)
        frame["RSI"] = self._rsi(frame["Close"], self.rsi_len)
        frame["MACD"], frame["MACD_SIGNAL"] = self._macd(frame["Close"])
        frame["ATR"] = self._atr(frame, self.atr_len)

        window = 20
        frame["SUPPORT"] = frame["Low"].rolling(window=window).min()
        frame["RESISTANCE"] = frame["High"].rolling(window=window).max()

        return frame.dropna().copy()

    def snapshot(self, analyzed: pd.DataFrame) -> IndicatorSnapshot:
        row = analyzed.iloc[-1]
        ts = analyzed.index[-1]
        if isinstance(ts, pd.Timestamp):
            ts = ts.to_pydatetime()
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)

        return IndicatorSnapshot(
            price=float(row["Close"]),
            ema_fast=float(row["EMA_FAST"]),
            ema_slow=float(row["EMA_SLOW"]),
            rsi=float(row["RSI"]),
            macd=float(row["MACD"]),
            macd_signal=float(row["MACD_SIGNAL"]),
            atr=float(row["ATR"]),
            support=float(row["SUPPORT"]),
            resistance=float(row["RESISTANCE"]),
            timestamp=ts,
        )

    def generate_signal(self, snap: IndicatorSnapshot) -> SignalResult:
        bull_points = 0
        bear_points = 0
        explanations: List[str] = []

        # Trend filter
        if snap.ema_fast > snap.ema_slow:
            bull_points += 2
            explanations.append(
                f"Trend is bullish: EMA{self.ema_fast_len} ({snap.ema_fast:.5f}) > EMA{self.ema_slow_len} ({snap.ema_slow:.5f})."
            )
        else:
            bear_points += 2
            explanations.append(
                f"Trend is bearish: EMA{self.ema_fast_len} ({snap.ema_fast:.5f}) < EMA{self.ema_slow_len} ({snap.ema_slow:.5f})."
            )

        # Momentum via RSI
        if snap.rsi < 30:
            bull_points += 2
            explanations.append(f"RSI is oversold at {snap.rsi:.2f}, supporting a potential long reversal.")
        elif snap.rsi > 70:
            bear_points += 2
            explanations.append(f"RSI is overbought at {snap.rsi:.2f}, supporting a potential short reversal.")
        elif snap.rsi > 55:
            bull_points += 1
            explanations.append(f"RSI at {snap.rsi:.2f} shows moderately bullish momentum.")
        elif snap.rsi < 45:
            bear_points += 1
            explanations.append(f"RSI at {snap.rsi:.2f} shows moderately bearish momentum.")
        else:
            explanations.append(f"RSI at {snap.rsi:.2f} is neutral.")

        # MACD confirmation
        if snap.macd > snap.macd_signal:
            bull_points += 2
            explanations.append(
                f"MACD ({snap.macd:.5f}) is above signal ({snap.macd_signal:.5f}), confirming bullish momentum."
            )
        else:
            bear_points += 2
            explanations.append(
                f"MACD ({snap.macd:.5f}) is below signal ({snap.macd_signal:.5f}), confirming bearish momentum."
            )

        # Proximity to support/resistance
        if snap.price <= snap.support * 1.002:
            bull_points += 1
            explanations.append(
                f"Price ({snap.price:.5f}) is near support ({snap.support:.5f}), favoring a long bounce setup."
            )
        if snap.price >= snap.resistance * 0.998:
            bear_points += 1
            explanations.append(
                f"Price ({snap.price:.5f}) is near resistance ({snap.resistance:.5f}), favoring a short rejection setup."
            )

        total = bull_points + bear_points
        if bull_points >= bear_points + 2:
            signal = "LONG"
            confidence = (bull_points / max(total, 1)) * 100
            entry = snap.price
            stop_loss = entry - 1.5 * snap.atr
            take_profit = entry + 2.5 * snap.atr
        elif bear_points >= bull_points + 2:
            signal = "SHORT"
            confidence = (bear_points / max(total, 1)) * 100
            entry = snap.price
            stop_loss = entry + 1.5 * snap.atr
            take_profit = entry - 2.5 * snap.atr
        else:
            signal = "WAIT"
            confidence = 50.0
            entry = snap.price
            stop_loss = entry - snap.atr
            take_profit = entry + snap.atr
            explanations.append("Signals are mixed, so no high-conviction entry is recommended.")

        explanations.append(
            f"Risk model uses ATR ({snap.atr:.5f}) for dynamic stop-loss and take-profit placement."
        )

        return SignalResult(
            signal=signal,
            confidence=round(confidence, 2),
            entry=round(entry, 5),
            stop_loss=round(stop_loss, 5),
            take_profit=round(take_profit, 5),
            explanations=explanations,
        )


def print_signal(symbol: str, snap: IndicatorSnapshot, result: SignalResult) -> None:
    print("\n" + "=" * 72)
    print(f"{symbol} | {snap.timestamp.isoformat()} | PRICE: {snap.price:.5f}")
    print(f"SIGNAL: {result.signal} | CONFIDENCE: {result.confidence:.2f}%")
    print(
        f"ENTRY: {result.entry:.5f} | STOP: {result.stop_loss:.5f} | TARGET: {result.take_profit:.5f}"
    )
    print("- Explanations:")
    for idx, item in enumerate(result.explanations, 1):
        print(f"  {idx}. {item}")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Real-time forex analyzer with explained signals")
    parser.add_argument("--symbol", default="EURUSD=X", help="Yahoo Finance forex symbol")
    parser.add_argument("--interval", default="1m", help="Candle interval (e.g., 1m, 5m, 15m)")
    parser.add_argument("--lookback", default="2d", help="Historical period (e.g., 1d, 5d)")
    parser.add_argument("--poll-seconds", type=int, default=30, help="Polling interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run a single analysis cycle")
    return parser.parse_args(argv)


def run(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    analyzer = ForexAnalyzer(symbol=args.symbol, interval=args.interval, lookback=args.lookback)

    print(
        f"Starting Forex Analyzer for {args.symbol} (interval={args.interval}, lookback={args.lookback})"
    )

    while True:
        try:
            raw = analyzer.fetch_market_data()
            analyzed = analyzer.compute_indicators(raw)
            snap = analyzer.snapshot(analyzed)
            signal = analyzer.generate_signal(snap)
            print_signal(args.symbol, snap, signal)
        except Exception as exc:
            print(f"[{datetime.now().isoformat()}] Error: {exc}", file=sys.stderr)

        if args.once:
            return 0
        time.sleep(max(args.poll_seconds, 5))


if __name__ == "__main__":
    raise SystemExit(run())
