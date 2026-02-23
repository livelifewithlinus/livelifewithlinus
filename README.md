# Forex Analyzer

A real-time forex signal analyzer that:

- fetches market data continuously,
- computes technical indicators,
- generates **LONG / SHORT / WAIT** entry signals,
- explains every signal with indicator-based reasoning,
- proposes ATR-based stop-loss and take-profit levels.

## Features

- **Real-time polling** from Yahoo Finance symbols (e.g., `EURUSD=X`, `GBPUSD=X`).
- Indicator stack:
  - EMA fast/slow trend filter,
  - RSI momentum / overbought / oversold,
  - MACD crossover confirmation,
  - Support / resistance proximity,
  - ATR-based risk management.
- Human-readable signal explanations for each cycle.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run once:

```bash
python forex_analyzer.py --symbol EURUSD=X --interval 1m --lookback 2d --once
```

Run continuously (every 30 seconds by default):

```bash
python forex_analyzer.py --symbol EURUSD=X --interval 1m --lookback 2d --poll-seconds 30
```

## Notes

- This tool is educational and not financial advice.
- Forex market availability depends on data provider coverage.
- You can tune logic in `generate_signal` for your own strategy/risk profile.
