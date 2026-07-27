from __future__ import annotations

from math import sqrt
from typing import Any


def _mean(values: list[float]) -> float:
    return sum(values) / max(len(values), 1)


def _standard_deviation(values: list[float]) -> float:
    if len(values) < 2:
        return 1.0
    average = _mean(values)
    variance = sum((item - average) ** 2 for item in values) / (len(values) - 1)
    return max(sqrt(variance), 1e-9)


def detect_change_point(
    records: list[dict[str, Any]],
    drift: float = 0.5,
    threshold: float = 5.0,
) -> dict[str, Any]:
    if len(records) < 30:
        raise ValueError("At least 30 market records are required for change-point detection")

    baseline_size = min(30, max(20, len(records) // 2))
    values = [float(item["realized_volatility_20d"]) for item in records]
    baseline = values[:baseline_size]
    center = _mean(baseline)
    scale = _standard_deviation(baseline)

    positive = 0.0
    negative = 0.0
    maximum = 0.0
    detected_index: int | None = None
    cusum_direction = "stable"
    active_direction: str | None = None

    for index in range(baseline_size, len(records)):
        standardized = (values[index] - center) / scale
        positive = max(0.0, positive + standardized - drift)
        negative = min(0.0, negative + standardized + drift)
        magnitude = max(positive, abs(negative))
        if magnitude > maximum:
            maximum = magnitude
        dominant = "increase" if positive >= abs(negative) else "decrease"
        if magnitude < threshold:
            active_direction = None
        elif active_direction != dominant:
            detected_index = index
            cusum_direction = dominant
            active_direction = dominant

    score = int(round(min(100.0, maximum / (threshold * 2.0) * 100.0)))
    latest_return = float(records[-1]["return_5d"])
    if detected_index is None:
        market_direction = "stable"
    elif cusum_direction == "decrease":
        market_direction = "stabilizing"
    else:
        market_direction = "upward" if latest_return >= 0 else "downward"

    return {
        "score": score,
        "detected_date": records[detected_index]["date"] if detected_index is not None else None,
        "direction": market_direction,
        "metric": "realized_volatility_20d",
        "baseline_mean": round(center, 4),
        "latest_value": round(values[-1], 4),
        "cusum_magnitude": round(maximum, 4),
    }
