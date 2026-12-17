"""Command line: python -m trader [COINS...] [--once] [--usage] [--set-position COIN NONE|LONG|SHORT]"""
import argparse
import logging
import time

from trader.adapters.storage import Storage
from trader.adapters.usage import print_report
from trader.app import build_app
from trader.config import Settings
from trader.domain.models import normalize_asset
from trader.scheduler import seconds_until_next_close


def main() -> None:
    parser = argparse.ArgumentParser(prog="trader", description="Crypto signal bot (alerts only, no trading).")
    parser.add_argument("coins", nargs="*", help="Coins to track, e.g. BTC ETH SOL (USDT pairs). Default: WATCHLIST in .env")
    parser.add_argument("--once", action="store_true", help="Run one analysis now and exit")
    parser.add_argument("--usage", action="store_true", help="Show token usage totals per day and exit")
    parser.add_argument("--set-position", nargs=2, metavar=("COIN", "NONE|LONG|SHORT"),
                        help="Tell the bot what you currently hold, e.g. --set-position BTC LONG")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = Settings.load()

    if args.usage:
        print_report(Storage(settings.db_path))
        return
    if args.set_position:
        coin, side = normalize_asset(args.set_position[0]), args.set_position[1].upper()
        if side not in ("NONE", "LONG", "SHORT"):
            raise SystemExit("Position must be NONE, LONG or SHORT.")
        Storage(settings.db_path).set_position(coin, side)
        print(f"{coin}: position set to {side}")
        return

    raw = args.coins or settings.watchlist or input("Coins to track (e.g. BTC ETH SOL): ").replace(",", " ").split()
    assets = list(dict.fromkeys(normalize_asset(c) for c in raw))
    if not assets:
        raise SystemExit("No coins given.")

    app = build_app(settings)
    logging.info("Tracking %s on %s with engine '%s' (alerts at confidence >= %d)",
                 ", ".join(assets), settings.timeframe, settings.engine, settings.confidence_threshold)
    if args.once:
        app.pipeline.run(assets)
        app.usage.log_run_summary()
        return
    while True:
        wait = seconds_until_next_close(settings.timeframe, time.time())
        logging.info("Next %s candle close in %.0f min", settings.timeframe, wait / 60)
        time.sleep(wait)
        app.pipeline.run(assets)
        app.usage.log_run_summary()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
