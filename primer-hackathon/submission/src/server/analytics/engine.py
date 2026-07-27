from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from typing import Any

from expert_lightrag import retrieve_market_principles
from server.analytics.anomaly import detect_anomalies, robust_z_score
from server.analytics.change_point import detect_change_point
from server.analytics.regime import classify_regime


ANALYSIS_VERSION = "four-lens-1.0.0"
FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures"
HISTORY_PATH = FIXTURE_DIR / "market_history.json"
NEWS_PATH = FIXTURE_DIR / "demo_news.json"
VALID_MARKETS = {"KOSPI", "KOSDAQ"}
VALID_LENSES = {"index", "sector", "volatility", "news"}
REQUIRED_FIELDS = {
    "date",
    "market",
    "index_close",
    "return_1d",
    "return_5d",
    "turnover",
    "turnover_20d_avg",
    "individual_net_buy",
    "foreign_net_buy",
    "institution_net_buy",
    "advancers",
    "decliners",
    "realized_volatility_20d",
    "news_count",
    "news_count_30d_avg",
    "news_sentiment",
    "sector_metrics",
}


def _clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(value, upper))


def calculate_fomo_pressure(
    anomaly_score: int,
    transition_score: int,
    regime: str,
) -> int:
    regime_weight = {
        "overheated": 90,
        "fearful": 88,
        "rising": 45,
        "recovering": 42,
        "neutral": 20,
    }[regime]
    return int(round(_clamp(anomaly_score * 0.40 + transition_score * 0.25 + regime_weight * 0.25)))


def _validate_records(records: list[dict[str, Any]], market: str) -> None:
    if len(records) < 60:
        raise ValueError(f"{market} requires at least 60 trading days")
    for index, record in enumerate(records):
        missing = REQUIRED_FIELDS - record.keys()
        if missing:
            raise ValueError(f"{market} record {index} missing fields: {', '.join(sorted(missing))}")
        if record["market"] != market:
            raise ValueError(f"{market} fixture contains a mismatched market value")


def _sector_lens(records: list[dict[str, Any]]) -> dict[str, Any]:
    current_sectors = records[-1]["sector_metrics"]
    history_by_sector: dict[str, list[dict[str, Any]]] = {}
    for record in records[:-1]:
        for sector in record["sector_metrics"]:
            history_by_sector.setdefault(sector["sector"], []).append(sector)

    radar: list[dict[str, Any]] = []
    for sector in current_sectors:
        history = history_by_sector.get(sector["sector"], [])[-30:]
        turnover_ratio = float(sector["turnover"]) / max(float(sector["turnover_20d_avg"]), 1.0)
        flow_z = robust_z_score(
            float(sector["individual_net_buy"]),
            [float(item["individual_net_buy"]) for item in history],
        )
        return_heat = _clamp(max(float(sector["return_1d"]), 0.0) / 3.0 * 100.0)
        turnover_heat = _clamp(max(turnover_ratio - 1.0, 0.0) / 1.5 * 100.0)
        flow_heat = _clamp(max(flow_z, 0.0) / 4.0 * 100.0)
        news_heat = _clamp(float(sector["news_count"]) / 10.0 * 100.0)
        focus = int(round(return_heat * 0.25 + turnover_heat * 0.30 + flow_heat * 0.30 + news_heat * 0.15))
        radar.append(
            {
                "sector": sector["sector"],
                "focus_score": focus,
                "return_1d": sector["return_1d"],
                "turnover_ratio": round(turnover_ratio, 3),
                "net_buy_anomaly": round(flow_z, 3),
            }
        )

    radar.sort(key=lambda item: item["focus_score"], reverse=True)
    leader = radar[0]
    return {
        "title": "산업별 관심 집중도",
        "leading_sector": leader["sector"],
        "leading_score": leader["focus_score"],
        "radar": radar,
        "summary": f"{leader['sector']}에 거래와 개인 관심이 가장 많이 모였습니다.",
    }


def _weather(regime: str, volatility: float) -> dict[str, str]:
    if regime == "fearful":
        return {"code": "storm-cloud", "label": "먹구름", "message": "가격 하락과 변동성 확대가 함께 나타났어요."}
    if regime == "overheated" or volatility >= 26:
        return {"code": "sun", "label": "뜨거운 해", "message": "시장의 움직임이 평소보다 뜨거워졌어요."}
    if regime in {"rising", "recovering"}:
        return {"code": "sun-cloud", "label": "해와 구름", "message": "회복 흐름과 경계 신호가 함께 있어요."}
    return {"code": "cloud", "label": "잔잔한 구름", "message": "변동성이 평소 범위에 머물고 있어요."}


def _regime_label(regime: str) -> str:
    return {
        "rising": "상승",
        "overheated": "과열",
        "fearful": "공포",
        "recovering": "회복",
        "neutral": "중립",
    }[regime]


def _market_summary(market: str, regime: str, sector: str) -> str:
    if regime == "overheated":
        return (
            f"{market}의 상승 속도와 거래 관심이 평소보다 빠릅니다. "
            f"특히 {sector}에 거래와 뉴스가 집중되고 있어요. "
            "상승이 계속된다는 의미는 아니며, 지금은 가격보다 투자 근거를 한 번 더 확인할 때입니다."
        )
    if regime == "fearful":
        return (
            f"{market}의 하락 폭과 변동성이 함께 커졌습니다. "
            "불안한 분위기가 판단을 서두르게 할 수 있어요. "
            "오늘 가격과 처음 세운 투자 근거를 나누어 확인해보세요."
        )
    if regime == "rising":
        return f"{market} 시장은 완만한 상승 흐름입니다. 과열 신호는 제한적이지만 투자 근거와 보유 기간을 먼저 확인해보세요."
    if regime == "recovering":
        return f"{market} 시장은 이전 하락 뒤 회복하는 모습입니다. 반등 자체보다 회복을 뒷받침하는 근거를 확인해보세요."
    return f"{market} 시장은 뚜렷한 과열이나 공포 없이 평소 범위에 있습니다. 가격 변화보다 세운 원칙을 유지하는 데 집중해보세요."


def analyze_market_records(
    market: str,
    records: list[dict[str, Any]],
    news_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    normalized = market.upper()
    if normalized not in VALID_MARKETS:
        raise ValueError("market must be KOSPI or KOSDAQ")
    _validate_records(records, normalized)

    anomaly = detect_anomalies(records)
    transition = detect_change_point(records)
    regime_result = classify_regime(records, anomaly["score"], transition)
    regime = regime_result["regime"]
    pressure = calculate_fomo_pressure(anomaly["score"], transition["score"], regime)
    current = records[-1]
    sector = _sector_lens(records)
    news_component = anomaly["components"]["news_count"]
    weather = _weather(regime, float(current["realized_volatility_20d"]))

    signals = {
        "index": regime_result["reasons"][0],
        "sector": f"{sector['leading_sector']} 관심 집중",
        "volatility": weather["message"],
        "news": (
            "긍정 뉴스 발생량이 평소보다 빠르게 늘었습니다"
            if news_component["score"] >= 60 and float(current["news_sentiment"]) >= 0
            else "뉴스 발생량은 평소 범위에 가깝습니다"
        ),
    }
    retrieval_query = f"{normalized} {_regime_label(regime)} 개인 순매수 거래대금 뉴스 {sector['leading_sector']} {signals['news']}"
    retrieval = retrieve_market_principles(retrieval_query, limit=3)
    questions = [item["question"] for item in retrieval["principles"]][:3]

    lenses = {
        "index": {
            "title": "지수",
            "index_close": current["index_close"],
            "return_1d": current["return_1d"],
            "return_5d": current["return_5d"],
            "market_temperature": pressure,
            "regime": regime,
            "regime_label": _regime_label(regime),
            "summary": signals["index"],
        },
        "sector": sector,
        "volatility": {
            "title": "변동성",
            "realized_volatility_20d": current["realized_volatility_20d"],
            "transition_score": transition["score"],
            "detected_date": transition["detected_date"],
            "direction": transition["direction"],
            "weather": weather,
            "summary": signals["volatility"],
        },
        "news": {
            "title": "소식",
            "icon": "carrier-pigeon",
            "news_count": current["news_count"],
            "news_count_30d_avg": current["news_count_30d_avg"],
            "news_sentiment": current["news_sentiment"],
            "anomaly_score": news_component["score"],
            "items": deepcopy(news_items or [])[:4],
            "summary": signals["news"],
        },
    }

    completeness = len(REQUIRED_FIELDS & current.keys()) / len(REQUIRED_FIELDS)
    return {
        "market": normalized,
        "as_of": current["date"],
        "regime": regime,
        "regime_label": _regime_label(regime),
        "anomaly_score": anomaly["score"],
        "transition_score": transition["score"],
        "fomo_pressure": pressure,
        "signals": signals,
        "lenses": lenses,
        "principles": retrieval["principles"],
        "questions": questions,
        "customer_summary": _market_summary(normalized, regime, sector["leading_sector"]),
        "analysis_details": {
            "anomaly": anomaly,
            "change_point": transition,
            "regime": regime_result,
        },
        "retrieval": {
            "query": retrieval_query,
            "backend": retrieval["backend"],
            "fallback_used": retrieval["fallback_used"],
        },
        "data_quality": {
            "is_demo": True,
            "completeness": round(completeness, 4),
            "trading_days": len(records),
        },
        "analysis_version": ANALYSIS_VERSION,
        "disclaimer": "시장 심리를 돌아보기 위한 정보이며 미래 수익률 예측이나 매수·매도 추천이 아닙니다.",
    }


class MarketAnalyticsService:
    def __init__(
        self,
        history_path: Path | str = HISTORY_PATH,
        news_path: Path | str = NEWS_PATH,
    ) -> None:
        self.history_path = Path(history_path)
        self.news_path = Path(news_path)

    @staticmethod
    def _load(path: Path) -> Any:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def analyze(self, market: str) -> dict[str, Any]:
        normalized = market.upper()
        if normalized not in VALID_MARKETS:
            raise ValueError("market must be KOSPI or KOSDAQ")
        history = self._load(self.history_path)
        news = self._load(self.news_path)
        return analyze_market_records(normalized, history[normalized], news[normalized])

    def get_lens(self, market: str, lens: str) -> dict[str, Any]:
        normalized_lens = lens.lower()
        if normalized_lens not in VALID_LENSES:
            raise ValueError("lens must be index, sector, volatility, or news")
        result = self.analyze(market)
        return {
            "market": result["market"],
            "as_of": result["as_of"],
            "lens": normalized_lens,
            "detail": result["lenses"][normalized_lens],
            "principles": result["principles"],
            "questions": result["questions"],
            "data_quality": result["data_quality"],
            "analysis_version": result["analysis_version"],
            "disclaimer": result["disclaimer"],
        }
