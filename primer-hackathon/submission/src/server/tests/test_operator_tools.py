from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from server.auth import AuthContext
from server.mcp_server import FomoShieldMCP
from server.tests.helpers import SAMPLE_SNAPSHOT, make_store


class OperatorToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.store = make_store(Path(self.temp.name))
        auth = AuthContext(role="operator", subject="operator-1", authenticated=True)
        self.server = FomoShieldMCP(auth, self.store)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_validation_rejects_missing_market_fields(self) -> None:
        invalid = {
            "snapshot_id": "bad",
            "as_of": "2026-07-10T15:30:00+09:00",
            "markets": {"KOSPI": {"index": 3000}},
        }
        result = self.server.operator.validate_market_data(invalid)
        self.assertFalse(result["valid"])
        self.assertTrue(result["errors"])

    def test_recalculate_and_publish_share_versioned_result(self) -> None:
        preview = self.server.operator.recalculate_score(
            SAMPLE_SNAPSHOT, "recalculate-1"
        )
        published = self.server.operator.publish_snapshot(
            preview, "publish-1", confirmed=True
        )
        snapshot = published["snapshot"]
        self.assertEqual(snapshot["score_version"], preview["score_version"])
        self.assertEqual(snapshot["data_snapshot_id"], preview["data_snapshot_id"])

        investor_view = self.server.investor.get_market_fomo("KOSPI")
        self.assertEqual(
            investor_view["markets"]["KOSPI"]["score"],
            preview["markets"]["KOSPI"]["score"],
        )

    def test_publish_requires_confirmation(self) -> None:
        preview = self.server.operator.recalculate_score(
            SAMPLE_SNAPSHOT, "recalculate-2"
        )
        with self.assertRaises(ValueError):
            self.server.operator.publish_snapshot(
                preview, "publish-2", confirmed=False
            )

    def test_audit_report_never_contains_private_reflection_text(self) -> None:
        self.store.save_reflection("private-user", "비밀 원문", {"score": 90})
        self.server.operator.recalculate_score(SAMPLE_SNAPSHOT, "recalculate-3")
        report = self.server.operator.get_audit_report()
        serialized = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("비밀 원문", serialized)
        self.assertNotIn("private-user", serialized)

    def test_operator_tool_set_has_no_private_reflection_reader(self) -> None:
        self.assertFalse(
            any("private" in name for name in self.server.visible_tool_names())
        )


if __name__ == "__main__":
    unittest.main()
