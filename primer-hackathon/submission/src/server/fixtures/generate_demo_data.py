from __future__ import annotations

from datetime import date, timedelta
import json
import math
from pathlib import Path


OUTPUT_DIR = Path(__file__).resolve().parent
TRADING_DAYS = 75


def _business_days(end: date, count: int) -> list[date]:
    days: list[date] = []
    current = end
    while len(days) < count:
        if current.weekday() < 5:
            days.append(current)
        current -= timedelta(days=1)
    return list(reversed(days))


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _sector_names(market: str) -> list[str]:
    if market == "KOSPI":
        return ["반도체", "자동차", "금융", "바이오", "2차전지"]
    return ["2차전지", "바이오", "반도체", "게임", "로봇"]


def _generate_market(market: str, days: list[date]) -> list[dict]:
    is_kosdaq = market == "KOSDAQ"
    close = 742.0 if is_kosdaq else 2860.0
    turnovers: list[float] = []
    news_counts: list[int] = []
    closes: list[float] = []
    records: list[dict] = []
    sectors = _sector_names(market)

    for index, trading_day in enumerate(days):
        cycle = math.sin(index / 4.7) * (0.24 if is_kosdaq else 0.16)
        if is_kosdaq and index >= 63:
            acceleration = 0.36 + (index - 63) * 0.095
        elif not is_kosdaq and index >= 66:
            acceleration = 0.17 + (index - 66) * 0.012
        else:
            acceleration = 0.02 * math.cos(index / 7.0)
        return_1d = cycle + acceleration
        close *= 1.0 + return_1d / 100.0
        closes.append(close)
        return_5d = (close / closes[-6] - 1.0) * 100.0 if len(closes) >= 6 else return_1d

        base_turnover = 7.2e12 if is_kosdaq else 10.8e12
        turnover_multiplier = 1.0 + 0.08 * math.sin(index / 3.4)
        if is_kosdaq and index >= 63:
            turnover_multiplier += 0.11 * (index - 62)
        turnover = base_turnover * turnover_multiplier
        turnover_avg = sum(turnovers[-20:]) / len(turnovers[-20:]) if turnovers else base_turnover
        turnovers.append(turnover)

        individual_net_buy = (1.1e11 if is_kosdaq else 0.7e11) * math.sin(index / 3.1)
        if is_kosdaq and index >= 63:
            individual_net_buy += 0.9e11 * (index - 62)
        elif not is_kosdaq and index >= 66:
            individual_net_buy += 0.35e11 * (index - 65)
        foreign_net_buy = -individual_net_buy * 0.58 + 0.35e11 * math.cos(index / 5.0)
        institution_net_buy = -(individual_net_buy + foreign_net_buy) * 0.72

        listed = 1730 if is_kosdaq else 930
        breadth_ratio = max(0.24, min(0.82, 0.51 + return_1d * 0.12))
        advancers = int(round(listed * breadth_ratio))
        decliners = listed - advancers

        volatility = (18.2 if is_kosdaq else 13.6) + 1.1 * math.sin(index / 6.2)
        if is_kosdaq and index >= 63:
            volatility += 1.18 * (index - 62)
        elif not is_kosdaq and index >= 66:
            volatility += 0.18 * (index - 65)

        base_news = 26 if is_kosdaq else 34
        news_count = int(round(base_news + 3 * math.sin(index / 4.0)))
        if is_kosdaq and index >= 63:
            news_count += 5 * (index - 62)
        news_avg = sum(news_counts[-30:]) / len(news_counts[-30:]) if news_counts else base_news
        news_counts.append(news_count)
        sentiment = max(-1.0, min(1.0, 0.08 + return_1d * 0.34))

        sector_metrics = []
        for sector_index, sector_name in enumerate(sectors):
            sector_wave = math.sin((index + sector_index * 2) / 4.2) * 0.34
            sector_return = return_1d * (0.72 + sector_index * 0.05) + sector_wave
            sector_multiplier = 1.0 + 0.08 * sector_index
            if is_kosdaq and index >= 63 and sector_name == "2차전지":
                sector_return += 0.65 + (index - 63) * 0.04
                sector_multiplier += 0.12 * (index - 62)
            sector_turnover_avg = base_turnover * (0.11 + sector_index * 0.015)
            sector_turnover = sector_turnover_avg * sector_multiplier
            sector_flow = individual_net_buy * (0.13 + sector_index * 0.025)
            if is_kosdaq and index >= 63 and sector_name == "2차전지":
                sector_flow *= 2.4
            sector_news = max(1, int(news_count * (0.10 + sector_index * 0.02)))
            if is_kosdaq and index >= 63 and sector_name == "2차전지":
                sector_news += 8
            sector_metrics.append(
                {
                    "sector": sector_name,
                    "return_1d": _round(sector_return),
                    "turnover": _round(sector_turnover, 2),
                    "turnover_20d_avg": _round(sector_turnover_avg, 2),
                    "individual_net_buy": _round(sector_flow, 2),
                    "news_count": sector_news,
                }
            )

        records.append(
            {
                "date": trading_day.isoformat(),
                "market": market,
                "index_close": _round(close, 2),
                "return_1d": _round(return_1d),
                "return_5d": _round(return_5d),
                "turnover": _round(turnover, 2),
                "turnover_20d_avg": _round(turnover_avg, 2),
                "individual_net_buy": _round(individual_net_buy, 2),
                "foreign_net_buy": _round(foreign_net_buy, 2),
                "institution_net_buy": _round(institution_net_buy, 2),
                "advancers": advancers,
                "decliners": decliners,
                "realized_volatility_20d": _round(volatility),
                "news_count": news_count,
                "news_count_30d_avg": _round(news_avg),
                "news_sentiment": _round(sentiment),
                "sector_metrics": sector_metrics,
            }
        )
    return records


def generate() -> None:
    days = _business_days(date(2026, 7, 10), TRADING_DAYS)
    history = {
        "KOSPI": _generate_market("KOSPI", days),
        "KOSDAQ": _generate_market("KOSDAQ", days),
    }
    news = {
        "KOSPI": [
            {"date": "2026-07-10", "title": "반도체 수출 기대에 대형주 관심 확대", "sentiment": 0.46, "sector": "반도체"},
            {"date": "2026-07-10", "title": "자동차 업종 실적 전망 점검", "sentiment": 0.21, "sector": "자동차"},
            {"date": "2026-07-09", "title": "외국인 수급과 환율 흐름 주목", "sentiment": -0.05, "sector": "금융"},
        ],
        "KOSDAQ": [
            {"date": "2026-07-10", "title": "2차전지 거래대금과 관련 소식 동반 증가", "sentiment": 0.72, "sector": "2차전지"},
            {"date": "2026-07-10", "title": "로봇 테마 종목 변동성 확대", "sentiment": 0.38, "sector": "로봇"},
            {"date": "2026-07-09", "title": "바이오 임상 기대와 확인된 사실 구분 필요", "sentiment": 0.18, "sector": "바이오"},
        ],
    }
    for path, payload in ((OUTPUT_DIR / "market_history.json", history), (OUTPUT_DIR / "demo_news.json", news)):
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
