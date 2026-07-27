from __future__ import annotations

from statistics import median
from typing import Any, Iterable


def _clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(value, upper))


def robust_z_score(value: float, samples: Iterable[float]) -> float:
    values = [float(item) for item in samples]
    if not values:
        return 0.0

    center = median(values)
    deviations = [abs(item - center) for item in values]
    mad = median(deviations)
    if mad <= 1e-12:
        scale = max(abs(center) * 0.05, 1.0)
        return (float(value) - center) / scale
    return 0.6745 * (float(value) - center) / mad


def anomaly_score_from_z(z_score: float, bidirectional: bool = False) -> int:
    effective = abs(z_score) if bidirectional else max(z_score, 0.0)
    return int(round(_clamp(effective / 4.0 * 100.0)))


def detect_anomalies(records: list[dict[str, Any]]) -> dict[str, Any]:
    if len(records) < 21:
        raise ValueError("At least 21 market records are required for anomaly detection")

    current = records[-1]
    history = records[-31:-1]
    metric_config = {
        "turnover": False,
        "individual_net_buy": True,
        "news_count": False,
    }
    components: dict[str, dict[str, Any]] = {}

    for metric, bidirectional in metric_config.items():
        value = float(current[metric])
        baseline = [float(item[metric]) for item in history]
        z_score = robust_z_score(value, baseline)
        components[metric] = {
            "value": value,
            "baseline_median": round(median(baseline), 4),
            "robust_z": round(z_score, 4),
            "score": anomaly_score_from_z(z_score, bidirectional),
            "direction": "high" if z_score >= 0 else "low",
        }

    overall = int(
        round(
            components["turnover"]["score"] * 0.40
            + components["individual_net_buy"]["score"] * 0.35
            + components["news_count"]["score"] * 0.25
        )
    )
    return {"score": overall, "components": components, "window": len(history)}
