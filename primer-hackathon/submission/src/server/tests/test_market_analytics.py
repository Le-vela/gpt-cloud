from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import unittest

from expert_lightrag import retrieve_market_principles
from server.analytics import (
    MarketAnalyticsService,
    analyze_market_records,
    classify_regime,
    detect_anomalies,
    detect_change_point,
)
from server.analytics.engine import REQUIRED_FIELDS


FIXTURE_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "market_history.json"


class MarketAnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.history = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        cls.service = MarketAnalyticsService()

    def test_fixture_has_required_schema_and_sixty_days(self) -> None:
        for market in ("KOSPI", "KOSDAQ"):
            self.assertGreaterEqual(len(self.history[market]), 60)
            self.assertTrue(REQUIRED_FIELDS.issubset(self.history[market][-1]))

    def test_normal_market_is_neutral_or_rising(self) -> None:
        result = analyze_market_records("KOSPI", self.history["KOSPI"][:60], [])
        self.assertIn(result["regime"], {"neutral", "rising"})

    def test_turnover_and_retail_surge_raise_anomaly_score(self) -> None:
        normal = deepcopy(self.history["KOSPI"][:60])
        surge = deepcopy(normal)
        normal_score = detect_anomalies(normal)["score"]
        surge[-1]["turnover"] *= 5
        surge[-1]["individual_net_buy"] = 2.5e12
        surge[-1]["news_count"] *= 5
        surge_score = detect_anomalies(surge)["score"]
        self.assertGreater(surge_score, normal_score)
        self.assertGreaterEqual(surge_score, 75)

    def test_volatility_jump_detects_change_point(self) -> None:
        records = [
            {
                "date": f"2026-01-{index + 1:02d}",
                "realized_volatility_20d": 12.0 + (index % 3) * 0.1,
                "return_5d": 0.4,
            }
            for index in range(45)
        ]
        records.extend(
            {
                "date": f"2026-03-{index + 1:02d}",
                "realized_volatility_20d": 28.0 + index,
                "return_5d": 4.2,
            }
            for index in range(15)
        )
        result = detect_change_point(records)
        self.assertIsNotNone(result["detected_date"])
        self.assertGreaterEqual(result["score"], 70)

    def test_falling_market_with_high_volatility_is_fearful(self) -> None:
        records = [
            {
                "return_5d": -0.5,
                "realized_volatility_20d": 15.0,
                "advancers": 470,
                "decliners": 460,
                "turnover": 10.0,
                "turnover_20d_avg": 10.0,
            }
            for _ in range(6)
        ]
        records[-1].update(
            {
                "return_5d": -6.2,
                "realized_volatility_20d": 33.0,
                "advancers": 120,
                "decliners": 810,
            }
        )
        result = classify_regime(records, 80, {"score": 90})
        self.assertEqual(result["regime"], "fearful")

    def test_fixture_analysis_is_deterministic(self) -> None:
        first = self.service.analyze("KOSDAQ")
        second = self.service.analyze("KOSDAQ")
        self.assertEqual(first, second)
        self.assertEqual(first["regime"], "overheated")

    def test_fallback_returns_related_principle(self) -> None:
        result = retrieve_market_principles("KOSDAQ 과열 개인 순매수 뉴스 증가")
        self.assertTrue(result["principles"])
        self.assertTrue(result["fallback_used"])


if __name__ == "__main__":
    unittest.main()
