from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from expert_lightrag import analyze_note


SCORE_VERSION = "fomo-1.0.0"
KNOWLEDGE_REVISION = "expert-kb-2026-07-10"


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(value, upper))


def _risk_level(score: int) -> str:
    if score >= 70:
        return "높음"
    if score >= 40:
        return "보통"
    return "낮음"


def calculate_market_score(market: str, data: dict[str, Any]) -> dict[str, Any]:
    change_percent = abs(float(data["change_percent"]))
    advance_ratio = float(data["advance_ratio"])
    volatility_percent = float(data["volatility_percent"])
    turnover_surge_ratio = float(data["turnover_surge_ratio"])
    news_heat = float(data["news_heat"])

    factors = {
        "price_momentum": round(_clamp(change_percent / 3.0 * 25.0, 0, 25), 2),
        "market_breadth": round(
            _clamp((advance_ratio - 0.5) / 0.5 * 20.0, 0, 20), 2
        ),
        "volatility": round(
            _clamp(volatility_percent / 3.0 * 20.0, 0, 20), 2
        ),
        "turnover_surge": round(
            _clamp((turnover_surge_ratio - 1.0) / 2.0 * 20.0, 0, 20), 2
        ),
        "news_heat": round(_clamp(news_heat / 100.0 * 15.0, 0, 15), 2),
    }
    score = int(round(sum(factors.values())))

    signals: list[str] = []
    if change_percent >= 2:
        signals.append("가격 변동 확대")
    if advance_ratio >= 0.7:
        signals.append("상승 종목 쏠림")
    if turnover_surge_ratio >= 1.5:
        signals.append("거래대금 급증")
    if news_heat >= 70:
        signals.append("뉴스 관심 과열")
    if not signals:
        signals.append("뚜렷한 과열 신호 없음")

    return {
        "market": market,
        "score": score,
        "level": _risk_level(score),
        "signals": signals,
        "factors": factors,
        "score_version": SCORE_VERSION,
    }


def recalculate_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    results = {
        market: calculate_market_score(market, values)
        for market, values in snapshot["markets"].items()
    }
    aggregate_score = int(
        round(sum(item["score"] for item in results.values()) / max(len(results), 1))
    )
    return {
        "data_snapshot_id": snapshot["snapshot_id"],
        "as_of": snapshot["as_of"],
        "markets": results,
        "aggregate": {
            "score": aggregate_score,
            "level": _risk_level(aggregate_score),
        },
        "score_version": SCORE_VERSION,
        "knowledge_revision": KNOWLEDGE_REVISION,
        "calculated_at": datetime.now(timezone.utc).isoformat(),
    }


def reflect_on_decision(
    note: str,
    context: dict[str, Any] | None = None,
    market_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reflection = analyze_note(note=note, context=context or {})
    personal_score = int(reflection["fomo_risk"]["score"])
    market_score = int(market_result["score"]) if market_result else None
    combined_score = (
        max(personal_score, int(round(personal_score * 0.7 + market_score * 0.3)))
        if market_score is not None
        else personal_score
    )

    return {
        "fomo_risk": {
            "score": combined_score,
            "level": _risk_level(combined_score),
            "personal_signal_score": personal_score,
            "market_score": market_score,
        },
        "emotion_signals": reflection["emotion_signals"],
        "evidence_sentences": reflection["evidence_sentences"],
        "pre_investment_questions": reflection["pre_investment_questions"],
        "hold_or_review_guidance": reflection["hold_or_review_guidance"],
        "decision_memory_tags": reflection["future_decision_memory_tags"],
        "matched_expert_checks": reflection["matched_expert_checks"],
        "score_version": SCORE_VERSION,
        "knowledge_revision": KNOWLEDGE_REVISION,
    }
