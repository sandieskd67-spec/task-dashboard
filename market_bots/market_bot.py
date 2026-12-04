"""Fetch public market history and print informational analysis and alerts."""

import argparse
import sys

from market_bots.analyzer import Analysis, analyze_prices


DEFAULT_SYMBOLS = {
    "stocks": ("AAPL", "MSFT", "SPY"),
    "crypto": ("BTC-USD", "ETH-USD"),
    "forex": ("EURUSD=X", "GBPUSD=X", "USDJPY=X"),
}


def fetch_closes(symbol: str, period: str) -> list[float]:
    try:
        import yfinance as yf
    except ImportError as error:
        raise RuntimeError(
            "yfinance is not installed; run "
            "`python -m pip install -r market_bots/requirements.txt`."
        ) from error

    try:
        history = yf.Ticker(symbol).history(
            period=period,
            interval="1d",
            auto_adjust=True,
            timeout=10,
        )
    except Exception as error:
        raise RuntimeError(f"market data request failed: {error}") from error
    if history.empty or "Close" not in history:
        raise RuntimeError("no daily price history was returned")
    closes = history["Close"].dropna().astype(float).tolist()
    if not closes:
        raise RuntimeError("no valid closing prices were returned")
    return closes


def print_analysis(symbol: str, analysis: Analysis) -> None:
    print(f"\n{symbol} - latest adjusted close: {analysis.last_price:.4f}")
    print(f"  Trend: {analysis.trend}")
    sma20 = f"{analysis.sma20:.4f}" if analysis.sma20 is not None else "not available"
    sma50 = f"{analysis.sma50:.4f}" if analysis.sma50 is not None else "not available"
    rsi14 = f"{analysis.rsi14:.1f}" if analysis.rsi14 is not None else "not available"
    print(f"  SMA 20/50: {sma20} / {sma50}    RSI 14: {rsi14}")
    if analysis.alerts:
        for alert in analysis.alerts:
            print(f"  Watch alert: {alert}")
    elif analysis.rsi14 is None:
        print("  Watch alert: unavailable (not enough history for RSI 14)")
    else:
        print("  Watch alert: none at the configured RSI thresholds")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Print daily trend and RSI watch alerts for stocks, crypto, or forex."
    )
    parser.add_argument(
        "--market",
        choices=("all", *DEFAULT_SYMBOLS.keys()),
        default="all",
        help="market group to analyze (default: all)",
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        help="override symbols for one selected market (Yahoo Finance ticker format)",
    )
    parser.add_argument(
        "--period",
        default="6mo",
        help="Yahoo Finance history period (default: 6mo)",
    )
    args = parser.parse_args(argv)
    if args.symbols and args.market == "all":
        parser.error("--symbols requires a single market selected with --market")

    markets = (
        {args.market: tuple(args.symbols)}
        if args.symbols
        else DEFAULT_SYMBOLS
        if args.market == "all"
        else {args.market: DEFAULT_SYMBOLS[args.market]}
    )
    failures = 0
    for market, symbols in markets.items():
        print(f"\n=== {market.title()} ===")
        for symbol in symbols:
            try:
                print_analysis(symbol, analyze_prices(fetch_closes(symbol, args.period)))
            except (RuntimeError, ValueError, OSError) as error:
                failures += 1
                print(f"{symbol}: unable to analyze data: {error}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
