from __future__ import annotations

from typing import Any

from expert_lightrag import retrieve_personal_notes
from server.auth import AuthContext
from server.analytics import MarketAnalyticsService
from server.data import DataStore
from server.scoring import calculate_market_score, reflect_on_decision


class InvestorTools:
    def __init__(self, auth: AuthContext, store: DataStore) -> None:
        self.auth = auth
        self.store = store
        self.market_analytics = MarketAnalyticsService()

    def analyze_market_fomo(self, market: str) -> dict[str, Any]:
        return self.market_analytics.analyze(market)

    def get_fomo_lens(self, market: str, lens: str) -> dict[str, Any]:
        return self.market_analytics.get_lens(market, lens)

    @staticmethod
    def _normalize_note_scope(
        market: str | None,
        lens: str | None,
    ) -> tuple[str | None, str | None]:
        normalized_market = market.upper() if market else None
        normalized_lens = lens.lower() if lens else None
        if normalized_market not in {None, "KOSPI", "KOSDAQ"}:
            raise ValueError("market must be KOSPI or KOSDAQ")
        if normalized_lens not in {None, "index", "sector", "volatility", "news"}:
            raise ValueError("lens must be index, sector, volatility, or news")
        return normalized_market, normalized_lens

    def save_market_note(
        self,
        market: str,
        lens: str,
        note: str,
        market_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        user_id = self.auth.require_subject()
        normalized_market, normalized_lens = self._normalize_note_scope(market, lens)
        cleaned_note = note.strip()
        if not cleaned_note:
            raise ValueError("note is required")
        if len(cleaned_note) > 4000:
            raise ValueError("note must be 4000 characters or fewer")
        return self.store.save_market_note(
            user_id,
            normalized_market,
            normalized_lens,
            cleaned_note,
            market_snapshot,
        )

    def list_market_notes(
        self,
        market: str | None = None,
        lens: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        user_id = self.auth.require_subject()
        normalized_market, normalized_lens = self._normalize_note_scope(market, lens)
        records = self.store.list_market_notes(
            user_id,
            normalized_market,
            normalized_lens,
            limit,
        )
        return {"records": records, "count": len(records)}

    def search_market_notes(
        self,
        query: str,
        market: str | None = None,
        lens: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        user_id = self.auth.require_subject()
        normalized_market, normalized_lens = self._normalize_note_scope(market, lens)
        records = self.store.list_market_notes(
            user_id,
            normalized_market,
            normalized_lens,
            100,
        )
        result = retrieve_personal_notes(query, records, limit)
        return {
            **result,
            "query": query,
            "count": len(result["records"]),
        }

    def get_market_fomo(self, market: str = "ALL") -> dict[str, Any]:
        snapshot = self.store.current_snapshot()
        normalized = market.upper()
        available = snapshot["markets"]
        if normalized != "ALL" and normalized not in available:
            raise ValueError("market must be KOSPI, KOSDAQ, or ALL")

        selected = (
            available.items()
            if normalized == "ALL"
            else [(normalized, available[normalized])]
        )
        results = {
            name: (
                values
                if "score" in values and "score_version" in values
                else calculate_market_score(name, values)
            )
            for name, values in selected
        }
        return {
            "data_snapshot_id": snapshot.get(
                "data_snapshot_id", snapshot.get("snapshot_id")
            ),
            "as_of": snapshot["as_of"],
            "source": snapshot.get("source", "operator-published"),
            "demo_data": True,
            "markets": results,
        }

    def reflect_on_decision(
        self,
        note: str,
        market: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not note.strip():
            raise ValueError("note is required")

        market_result = None
        snapshot_id = None
        as_of = None
        if market:
            market_payload = self.get_market_fomo(market)
            normalized = market.upper()
            if normalized == "ALL":
                scores = [item["score"] for item in market_payload["markets"].values()]
                market_result = {
                    "score": int(round(sum(scores) / max(len(scores), 1)))
                }
            else:
                market_result = market_payload["markets"][normalized]
            snapshot_id = market_payload["data_snapshot_id"]
            as_of = market_payload["as_of"]

        result = reflect_on_decision(note, context, market_result)
        result["market_context"] = {
            "market": market,
            "data_snapshot_id": snapshot_id,
            "as_of": as_of,
            "demo_data": bool(market),
        }
        result["disclaimer"] = (
            "투자 판단을 대신하지 않는 자기 점검용 정보이며 매수·매도 권유가 아닙니다."
        )
        return result

    def save_reflection(
        self,
        note: str,
        reflection: dict[str, Any],
    ) -> dict[str, Any]:
        user_id = self.auth.require_subject()
        return self.store.save_reflection(user_id, note, reflection)
