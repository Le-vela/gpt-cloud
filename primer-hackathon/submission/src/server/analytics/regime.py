from __future__ import annotations

from typing import Any


REGIMES = {"rising", "overheated", "fearful", "recovering", "neutral"}


def classify_regime(
    records: list[dict[str, Any]],
    anomaly_score: int,
    transition: dict[str, Any],
) -> dict[str, Any]:
    if len(records) < 6:
        raise ValueError("At least 6 market records are required for regime classification")

    current = records[-1]
    return_5d = float(current["return_5d"])
    volatility = float(current["realized_volatility_20d"])
    advancers = int(current["advancers"])
    decliners = int(current["decliners"])
    breadth = advancers / max(advancers + decliners, 1)
    turnover_ratio = float(current["turnover"]) / max(
        float(current["turnover_20d_avg"]), 1.0
    )
    prior_return = float(records[-6]["return_5d"])
    reasons: list[str] = []

    if return_5d <= -3.0 and (volatility >= 24.0 or breadth <= 0.35):
        regime = "fearful"
        reasons.extend(["5일 수익률이 빠르게 하락했습니다", "하락 종목과 변동성이 함께 늘었습니다"])
    elif (
        return_5d >= 3.5
        and breadth >= 0.58
        and (anomaly_score >= 60 or turnover_ratio >= 1.6)
    ):
        regime = "overheated"
        reasons.extend(["짧은 기간의 상승 속도가 빠릅니다", "거래 관심이 평소보다 집중됐습니다"])
    elif prior_return <= -1.5 and return_5d > 0.5 and breadth >= 0.50:
        regime = "recovering"
        reasons.extend(["이전 하락 뒤 지수가 반등했습니다", "상승 종목 수가 다시 늘고 있습니다"])
    elif return_5d >= 1.0 and breadth >= 0.52:
        regime = "rising"
        reasons.extend(["지수와 상승 종목 수가 함께 늘었습니다", "과열 기준에는 아직 도달하지 않았습니다"])
    else:
        regime = "neutral"
        reasons.extend(["상승과 하락 신호가 한쪽으로 치우치지 않았습니다", "뚜렷한 과열·공포 전환은 보이지 않습니다"])

    if transition["score"] >= 65:
        reasons.append("최근 시장 흐름의 전환 강도가 높습니다")

    return {
        "regime": regime,
        "reasons": reasons[:3],
        "metrics": {
            "return_5d": round(return_5d, 4),
            "breadth_ratio": round(breadth, 4),
            "turnover_ratio": round(turnover_ratio, 4),
            "realized_volatility_20d": round(volatility, 4),
        },
    }
