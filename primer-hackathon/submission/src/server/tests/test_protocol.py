from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from server.auth import AuthContext
from server.mcp_server import FomoShieldMCP
from server.tests.helpers import make_store


class ProtocolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.server = FomoShieldMCP(
            AuthContext(), make_store(Path(self.temp.name))
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_initialize_declares_tools_capability(self) -> None:
        response = self.server.handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-11-25"},
            }
        )
        self.assertIn("tools", response["result"]["capabilities"])

    def test_tools_list_contains_annotations(self) -> None:
        response = self.server.handle(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        )
        tools = response["result"]["tools"]
        self.assertTrue(all("annotations" in tool for tool in tools))
        specs = {tool["name"]: tool for tool in tools}
        for name in ("analyze_market_fomo", "get_fomo_lens"):
            self.assertTrue(specs[name]["annotations"]["readOnlyHint"])
            self.assertFalse(specs[name]["annotations"]["destructiveHint"])

    def test_tools_call_returns_structured_content(self) -> None:
        response = self.server.handle(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "investor_get_market_fomo",
                    "arguments": {"market": "KOSDAQ"},
                },
            }
        )
        self.assertFalse(response["result"]["isError"])
        self.assertIn("structuredContent", response["result"])

    def test_invalid_market_and_lens_are_rejected(self) -> None:
        invalid_market = self.server.handle(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "analyze_market_fomo",
                    "arguments": {"market": "NASDAQ"},
                },
            }
        )
        invalid_lens = self.server.handle(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {
                    "name": "get_fomo_lens",
                    "arguments": {"market": "KOSPI", "lens": "memo"},
                },
            }
        )
        self.assertTrue(invalid_market["result"]["isError"])
        self.assertTrue(invalid_lens["result"]["isError"])

    def test_market_note_tool_annotations_match_side_effects(self) -> None:
        server = FomoShieldMCP(
            AuthContext(role="investor", subject="user-1", authenticated=True),
            self.server.investor.store,
        )
        response = server.handle(
            {"jsonrpc": "2.0", "id": 6, "method": "tools/list", "params": {}}
        )
        specs = {tool["name"]: tool for tool in response["result"]["tools"]}
        self.assertFalse(specs["save_market_note"]["annotations"]["readOnlyHint"])
        self.assertFalse(specs["save_market_note"]["annotations"]["destructiveHint"])
        for name in ("list_market_notes", "search_market_notes"):
            self.assertTrue(specs[name]["annotations"]["readOnlyHint"])
            self.assertFalse(specs[name]["annotations"]["destructiveHint"])


if __name__ == "__main__":
    unittest.main()
