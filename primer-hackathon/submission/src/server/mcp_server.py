from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Callable


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from server.auth import AuthContext, AuthorizationError
from server.data import DataStore
from server.tools import InvestorTools, OperatorTools


PROTOCOL_VERSION = "2025-11-25"
SERVER_VERSION = "0.4.0"


def _object_schema(properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    return schema


TOOL_SPECS: dict[str, dict[str, Any]] = {
    "analyze_market_fomo": {
        "name": "analyze_market_fomo",
        "title": "4가지 시장 렌즈로 FOMO 살펴보기",
        "description": "데모 시장 데이터로 KOSPI 또는 KOSDAQ의 지수·산업·변동성·소식 신호를 함께 살펴보고 쉬운 설명과 확인 질문을 반환합니다. 미래 수익률이나 매매 방향을 예측하지 않습니다.",
        "inputSchema": _object_schema(
            {
                "market": {
                    "type": "string",
                    "enum": ["KOSPI", "KOSDAQ"],
                }
            },
            ["market"],
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "get_fomo_lens": {
        "name": "get_fomo_lens",
        "title": "시장 렌즈 자세히 보기",
        "description": "KOSPI 또는 KOSDAQ에서 지수·산업·변동성·소식 중 하나의 상세 분석을 반환합니다. 모든 수치는 데모 데이터입니다.",
        "inputSchema": _object_schema(
            {
                "market": {
                    "type": "string",
                    "enum": ["KOSPI", "KOSDAQ"],
                },
                "lens": {
                    "type": "string",
                    "enum": ["index", "sector", "volatility", "news"],
                },
            },
            ["market", "lens"],
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "save_market_note": {
        "name": "save_market_note",
        "title": "시장 렌즈 메모 저장",
        "description": "인증된 사용자가 선택한 시장과 렌즈에 개인 메모를 추가합니다. 계좌·주문 데이터는 저장하지 않으며 기존 기록을 덮어쓰지 않습니다.",
        "inputSchema": _object_schema(
            {
                "market": {"type": "string", "enum": ["KOSPI", "KOSDAQ"]},
                "lens": {
                    "type": "string",
                    "enum": ["index", "sector", "volatility", "news"],
                },
                "note": {"type": "string", "minLength": 1, "maxLength": 4000},
                "market_snapshot": {"type": "object", "additionalProperties": True},
            },
            ["market", "lens", "note"],
        ),
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
    },
    "list_market_notes": {
        "name": "list_market_notes",
        "title": "시장 메모 기록 보기",
        "description": "인증된 사용자의 개인 시장 메모를 날짜 역순으로 조회합니다.",
        "inputSchema": _object_schema(
            {
                "market": {
                    "type": ["string", "null"],
                    "enum": ["KOSPI", "KOSDAQ", None],
                },
                "lens": {
                    "type": ["string", "null"],
                    "enum": ["index", "sector", "volatility", "news", None],
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
            }
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "search_market_notes": {
        "name": "search_market_notes",
        "title": "내 시장 메모에서 찾기",
        "description": "인증된 사용자의 개인 메모 안에서 시장·렌즈·본문과 관련된 기록을 검색합니다.",
        "inputSchema": _object_schema(
            {
                "query": {"type": "string", "minLength": 1},
                "market": {
                    "type": ["string", "null"],
                    "enum": ["KOSPI", "KOSDAQ", None],
                },
                "lens": {
                    "type": ["string", "null"],
                    "enum": ["index", "sector", "volatility", "news", None],
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 10},
            },
            ["query"],
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "investor_get_market_fomo": {
        "name": "investor_get_market_fomo",
        "title": "시장 FOMO 조회",
        "description": "공개 데모 시장 데이터로 KOSPI 또는 KOSDAQ의 FOMO 수준과 산식 버전을 조회합니다.",
        "inputSchema": _object_schema(
            {
                "market": {
                    "type": "string",
                    "enum": ["KOSPI", "KOSDAQ", "ALL"],
                    "default": "ALL",
                }
            }
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "investor_reflect_on_decision": {
        "name": "investor_reflect_on_decision",
        "title": "투자 판단 돌아보기",
        "description": "투자자의 문장에서 FOMO 신호를 점검하고 행동 전 질문과 재검토 안내를 생성합니다. 매수·매도 권유를 하지 않습니다.",
        "inputSchema": _object_schema(
            {
                "note": {"type": "string", "minLength": 1},
                "market": {
                    "type": ["string", "null"],
                    "enum": ["KOSPI", "KOSDAQ", "ALL", None],
                },
                "context": {"type": "object", "additionalProperties": True},
            },
            ["note"],
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "investor_save_reflection": {
        "name": "investor_save_reflection",
        "title": "개인 복기 저장",
        "description": "인증된 투자자의 개인 복기를 비공개 저장소에 추가합니다. 기존 기록을 삭제하거나 덮어쓰지 않습니다.",
        "inputSchema": _object_schema(
            {
                "note": {"type": "string", "minLength": 1},
                "reflection": {"type": "object", "additionalProperties": True},
            },
            ["note", "reflection"],
        ),
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
    },
    "operator_validate_market_data": {
        "name": "operator_validate_market_data",
        "title": "시장 데이터 검증",
        "description": "증권사 또는 승인된 운영자 전용 도구입니다. 시장 스냅샷의 필수 필드, 범위, 타임스탬프를 검증합니다.",
        "inputSchema": _object_schema(
            {"snapshot": {"type": "object", "additionalProperties": True}},
            ["snapshot"],
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "operator_recalculate_score": {
        "name": "operator_recalculate_score",
        "title": "시장 점수 재계산",
        "description": "증권사 또는 승인된 운영자 전용 도구입니다. 검증된 스냅샷을 공통 엔진으로 재계산하고 감사 이벤트를 기록합니다.",
        "inputSchema": _object_schema(
            {
                "snapshot": {"type": "object", "additionalProperties": True},
                "operation_id": {"type": "string", "minLength": 1},
            },
            ["snapshot", "operation_id"],
        ),
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "operator_publish_snapshot": {
        "name": "operator_publish_snapshot",
        "title": "시장 점수 배포",
        "description": "증권사 또는 승인된 운영자 전용 도구입니다. 명시적 확인 후 재계산된 점수를 데모 공개 저장소에 배포합니다.",
        "inputSchema": _object_schema(
            {
                "recalculated_snapshot": {
                    "type": "object",
                    "additionalProperties": True,
                },
                "operation_id": {"type": "string", "minLength": 1},
                "confirmed": {"type": "boolean"},
            },
            ["recalculated_snapshot", "operation_id", "confirmed"],
        ),
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    "operator_get_audit_report": {
        "name": "operator_get_audit_report",
        "title": "운영 감사 기록 조회",
        "description": "증권사 또는 승인된 운영자 전용 도구입니다. 개인 복기 원문을 제외한 점수 계산·배포 기록을 조회합니다.",
        "inputSchema": _object_schema(
            {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                }
            }
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
}


PUBLIC_TOOLS = {
    "analyze_market_fomo",
    "get_fomo_lens",
    "investor_get_market_fomo",
    "investor_reflect_on_decision",
}
INVESTOR_TOOLS = PUBLIC_TOOLS | {
    "investor_save_reflection",
    "save_market_note",
    "list_market_notes",
    "search_market_notes",
}
OPERATOR_TOOLS = INVESTOR_TOOLS | {
    "operator_validate_market_data",
    "operator_recalculate_score",
    "operator_publish_snapshot",
    "operator_get_audit_report",
}


class FomoShieldMCP:
    def __init__(
        self,
        auth: AuthContext | None = None,
        store: DataStore | None = None,
    ) -> None:
        self.auth = auth or AuthContext.from_environment()
        self.store = store or DataStore()
        self.investor = InvestorTools(self.auth, self.store)
        self.operator = OperatorTools(self.auth, self.store)

    def visible_tool_names(self) -> set[str]:
        if self.auth.authenticated and self.auth.role == "operator":
            return OPERATOR_TOOLS
        if self.auth.authenticated and self.auth.role == "investor":
            return INVESTOR_TOOLS
        return PUBLIC_TOOLS

    def _dispatch(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in self.visible_tool_names():
            if name in TOOL_SPECS:
                raise AuthorizationError("Tool is not available for the current role")
            raise ValueError(f"Unknown tool: {name}")

        handlers: dict[str, Callable[..., dict[str, Any]]] = {
            "analyze_market_fomo": self.investor.analyze_market_fomo,
            "get_fomo_lens": self.investor.get_fomo_lens,
            "save_market_note": self.investor.save_market_note,
            "list_market_notes": self.investor.list_market_notes,
            "search_market_notes": self.investor.search_market_notes,
            "investor_get_market_fomo": self.investor.get_market_fomo,
            "investor_reflect_on_decision": self.investor.reflect_on_decision,
            "investor_save_reflection": self.investor.save_reflection,
            "operator_validate_market_data": self.operator.validate_market_data,
            "operator_recalculate_score": self.operator.recalculate_score,
            "operator_publish_snapshot": self.operator.publish_snapshot,
            "operator_get_audit_report": self.operator.get_audit_report,
        }
        return handlers[name](**arguments)

    @staticmethod
    def _success(request_id: str | int, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    @staticmethod
    def _error(
        request_id: str | int | None,
        code: int,
        message: str,
    ) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": code, "message": message},
        }

    @staticmethod
    def _tool_result(payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                }
            ],
            "structuredContent": payload,
            "isError": False,
        }

    @staticmethod
    def _tool_error(message: str) -> dict[str, Any]:
        return {
            "content": [{"type": "text", "text": message}],
            "isError": True,
        }

    def handle(self, request: dict[str, Any]) -> dict[str, Any] | None:
        request_id = request.get("id")
        method = request.get("method")
        if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
            return self._error(request_id, -32600, "Invalid JSON-RPC request")

        if request_id is None:
            return None

        if method == "initialize":
            requested_version = str(
                request.get("params", {}).get("protocolVersion", PROTOCOL_VERSION)
            )
            negotiated = (
                requested_version
                if requested_version in {"2025-11-25", "2025-06-18"}
                else PROTOCOL_VERSION
            )
            return self._success(
                request_id,
                {
                    "protocolVersion": negotiated,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {
                        "name": "fomo-shield",
                        "version": SERVER_VERSION,
                    },
                    "instructions": (
                        "Use investor tools for reflection. Operator tools require a valid "
                        "operator token and must never expose private reflection text."
                    ),
                },
            )

        if method == "ping":
            return self._success(request_id, {})

        if method == "tools/list":
            tools = [
                TOOL_SPECS[name]
                for name in TOOL_SPECS
                if name in self.visible_tool_names()
            ]
            return self._success(request_id, {"tools": tools})

        if method == "tools/call":
            params = request.get("params", {})
            name = params.get("name")
            arguments = params.get("arguments", {})
            if not isinstance(name, str) or not isinstance(arguments, dict):
                return self._error(request_id, -32602, "Invalid tool-call parameters")
            try:
                payload = self._dispatch(name, arguments)
                result = self._tool_result(payload)
            except (AuthorizationError, ValueError, TypeError, KeyError) as exc:
                result = self._tool_error(str(exc))
            return self._success(request_id, result)

        return self._error(request_id, -32601, f"Method not found: {method}")


def serve_stdio() -> None:
    server = FomoShieldMCP()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError("Message must be a JSON object")
            response = server.handle(request)
        except (json.JSONDecodeError, ValueError) as exc:
            response = FomoShieldMCP._error(None, -32700, str(exc))
        except Exception as exc:
            print(f"FOMO Shield server error: {exc}", file=sys.stderr)
            response = FomoShieldMCP._error(None, -32603, "Internal server error")
        if response is not None:
            print(
                json.dumps(response, ensure_ascii=False, separators=(",", ":")),
                flush=True,
            )


if __name__ == "__main__":
    serve_stdio()
