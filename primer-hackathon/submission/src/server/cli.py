from __future__ import annotations

import argparse
import json

from server.analytics import MarketAnalyticsService


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the deterministic FOMO Shield market demo")
    parser.add_argument("--market", required=True, choices=["KOSPI", "KOSDAQ"])
    parser.add_argument("--lens", choices=["index", "sector", "volatility", "news"])
    args = parser.parse_args()

    service = MarketAnalyticsService()
    result = service.get_lens(args.market, args.lens) if args.lens else service.analyze(args.market)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
