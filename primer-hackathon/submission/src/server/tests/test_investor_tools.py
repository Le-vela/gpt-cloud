from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from server.auth import AuthContext
from server.mcp_server import FomoShieldMCP
from server.tests.helpers import make_store


class InvestorToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.store = make_store(Path(self.temp.name))

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_public_role_sees_only_public_investor_tools(self) -> None:
        server = FomoShieldMCP(AuthContext(), self.store)
        self.assertEqual(
            server.visible_tool_names(),
            {
                "analyze_market_fomo",
                "get_fomo_lens",
                "investor_get_market_fomo",
                "investor_reflect_on_decision",
            },
        )

    def test_four_lens_analysis_returns_customer_output(self) -> None:
        server = FomoShieldMCP(AuthContext(), self.store)
        result = server.investor.analyze_market_fomo("KOSDAQ")
        self.assertEqual(set(result["lenses"]), {"index", "sector", "volatility", "news"})
        self.assertLessEqual(len(result["questions"]), 3)
        self.assertTrue(result["data_quality"]["is_demo"])

    def test_market_score_uses_shared_scoring_version(self) -> None:
        server = FomoShieldMCP(AuthContext(), self.store)
        result = server.investor.get_market_fomo("KOSPI")
        self.assertEqual(result["markets"]["KOSPI"]["score_version"], "fomo-1.0.0")
        self.assertTrue(result["demo_data"])

    def test_reflection_returns_questions_without_trade_instruction(self) -> None:
        server = FomoShieldMCP(AuthContext(), self.store)
        result = server.investor.reflect_on_decision(
            "급등해서 지금 안 사면 늦을 것 같다.", "KOSPI"
        )
        self.assertTrue(result["pre_investment_questions"])
        self.assertIn("매수·매도 권유가 아닙니다", result["disclaimer"])

    def test_authenticated_investor_can_save_private_reflection(self) -> None:
        auth = AuthContext(role="investor", subject="user-1", authenticated=True)
        server = FomoShieldMCP(auth, self.store)
        saved = server.investor.save_reflection("메모", {"score": 70})
        records = json.loads(self.store.reflections_path.read_text(encoding="utf-8"))
        self.assertTrue(saved["saved"])
        self.assertEqual(records[0]["user_id"], "user-1")

    def test_market_notes_are_private_and_searchable(self) -> None:
        auth = AuthContext(role="investor", subject="user-1", authenticated=True)
        server = FomoShieldMCP(auth, self.store)
        saved = server.investor.save_market_note(
            "KOSDAQ",
            "sector",
            "2차전지 거래 집중이 지속되는지 다음 주에 확인한다.",
            {"leading_sector": "2차전지", "focus_score": 89},
        )
        listed = server.investor.list_market_notes("KOSDAQ", "sector")
        searched = server.investor.search_market_notes("2차전지")

        self.assertEqual(saved["market"], "KOSDAQ")
        self.assertNotIn("user_id", saved)
        self.assertEqual(listed["count"], 1)
        self.assertEqual(searched["count"], 1)
        self.assertTrue(searched["fallback_used"])

        other = FomoShieldMCP(
            AuthContext(role="investor", subject="user-2", authenticated=True),
            self.store,
        )
        self.assertEqual(other.investor.list_market_notes()["count"], 0)

    def test_public_role_cannot_read_or_save_market_notes(self) -> None:
        server = FomoShieldMCP(AuthContext(), self.store)
        for name, arguments in (
            (
                "save_market_note",
                {"market": "KOSPI", "lens": "index", "note": "개인 메모"},
            ),
            ("list_market_notes", {}),
            ("search_market_notes", {"query": "메모"}),
        ):
            response = server.handle(
                {
                    "jsonrpc": "2.0",
                    "id": name,
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments},
                }
            )
            self.assertTrue(response["result"]["isError"])

    def test_investor_cannot_call_operator_tool(self) -> None:
        auth = AuthContext(role="investor", subject="user-1", authenticated=True)
        server = FomoShieldMCP(auth, self.store)
        response = server.handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "operator_get_audit_report",
                    "arguments": {},
                },
            }
        )
        self.assertTrue(response["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
