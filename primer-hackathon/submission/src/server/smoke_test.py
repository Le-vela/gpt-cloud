from __future__ import annotations

import json
from pathlib import Path
import tempfile

from server.auth import AuthContext
from server.data import DataStore
from server.mcp_server import FomoShieldMCP


def call(server: FomoShieldMCP, request_id: int, name: str, arguments: dict) -> dict:
    response = server.handle(
        {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    )
    if "error" in response:
        raise RuntimeError(response["error"])
    content = response["result"]["content"][0]["text"]
    return json.loads(content)


def main() -> None:
    server = FomoShieldMCP()
    analysis = call(server, 1, "analyze_market_fomo", {"market": "KOSDAQ"})
    lens = call(
        server,
        2,
        "get_fomo_lens",
        {"market": "KOSDAQ", "lens": "sector"},
    )
    assert analysis["market"] == "KOSDAQ"
    assert len(analysis["lenses"]) == 4
    assert analysis["principles"]
    assert lens["lens"] == "sector"

    with tempfile.TemporaryDirectory() as directory:
        private_server = FomoShieldMCP(
            AuthContext(role="investor", subject="smoke-user", authenticated=True),
            DataStore(Path(directory)),
        )
        saved = call(
            private_server,
            3,
            "save_market_note",
            {
                "market": "KOSDAQ",
                "lens": "sector",
                "note": "2차전지 관심 집중을 다음 분석 때 다시 확인한다.",
                "market_snapshot": {"leading_sector": "2차전지", "score": 89},
            },
        )
        searched = call(
            private_server,
            4,
            "search_market_notes",
            {"query": "2차전지"},
        )
        assert saved["note_id"]
        assert searched["count"] == 1

    print(
        "MCP smoke test passed: "
        f"{analysis['market']} / {analysis['regime']} / "
        f"FOMO {analysis['fomo_pressure']} / 4 lenses / private note search"
    )


if __name__ == "__main__":
    main()
