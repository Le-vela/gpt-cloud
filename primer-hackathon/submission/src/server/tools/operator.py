from __future__ import annotations

from datetime import datetime
from typing import Any

from server.auth import AuthContext
from server.data import DataStore
from server.scoring import recalculate_snapshot


REQUIRED_MARKET_FIELDS = {
    "index",
    "change_percent",
    "advance_ratio",
    "volatility_percent",
    "turnover_surge_ratio",
    "news_heat",
}


class OperatorTools:
    def __init__(self, auth: AuthContext, store: DataStore) -> None:
        self.auth = auth
        self.store = store

    def _require_operator(self) -> str:
        self.auth.require({"operator"})
        return self.auth.subject or "unknown-operator"

    def validate_market_data(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        self._require_operator()
        errors: list[str] = []
        warnings: list[str] = []

        for field in ("snapshot_id", "as_of", "markets"):
            if field not in snapshot:
                errors.append(f"Missing required field: {field}")

        if "as_of" in snapshot:
            try:
                datetime.fromisoformat(str(snapshot["as_of"]))
            except ValueError:
                errors.append("as_of must be an ISO 8601 timestamp")

        markets = snapshot.get("markets")
        if not isinstance(markets, dict) or not markets:
            errors.append("markets must be a non-empty object")
        else:
            for market, values in markets.items():
                if not isinstance(values, dict):
                    errors.append(f"{market} must be an object")
                    continue
                missing = sorted(REQUIRED_MARKET_FIELDS - values.keys())
                if missing:
                    errors.append(f"{market} missing fields: {', '.join(missing)}")
                    continue
                ranges = {
                    "index": (0, 100000),
                    "change_percent": (-30, 30),
                    "advance_ratio": (0, 1),
                    "volatility_percent": (0, 30),
                    "turnover_surge_ratio": (0, 20),
                    "news_heat": (0, 100),
                }
                for field, (minimum, maximum) in ranges.items():
                    try:
                        value = float(values[field])
                    except (TypeError, ValueError):
                        errors.append(f"{market}.{field} must be numeric")
                        continue
                    if not minimum <= value <= maximum:
                        errors.append(
                            f"{market}.{field} must be between {minimum} and {maximum}"
                        )
                try:
                    turnover_surge = float(values.get("turnover_surge_ratio", 0) or 0)
                except (TypeError, ValueError):
                    turnover_surge = 0
                if turnover_surge >= 5:
                    warnings.append(f"{market} turnover surge requires source review")

        return {
            "valid": not errors,
            "errors": errors,
            "warnings": warnings,
            "data_snapshot_id": snapshot.get("snapshot_id"),
        }

    def recalculate_score(
        self,
        snapshot: dict[str, Any],
        operation_id: str,
    ) -> dict[str, Any]:
        actor = self._require_operator()
        validation = self.validate_market_data(snapshot)
        if not validation["valid"]:
            raise ValueError("Market data validation failed: " + "; ".join(validation["errors"]))
        result = recalculate_snapshot(snapshot)
        result["status"] = "preview"
        result["operation_id"] = operation_id
        self.store.append_audit(
            {
                "operation_id": operation_id,
                "action": "recalculate_score",
                "actor": actor,
                "data_snapshot_id": result["data_snapshot_id"],
                "score_version": result["score_version"],
                "knowledge_revision": result["knowledge_revision"],
            }
        )
        return result

    def publish_snapshot(
        self,
        recalculated_snapshot: dict[str, Any],
        operation_id: str,
        confirmed: bool,
    ) -> dict[str, Any]:
        actor = self._require_operator()
        if not confirmed:
            raise ValueError("Explicit confirmation is required before publication")
        required = {
            "data_snapshot_id",
            "markets",
            "aggregate",
            "score_version",
            "knowledge_revision",
            "calculated_at",
        }
        missing = sorted(required - recalculated_snapshot.keys())
        if missing:
            raise ValueError("Recalculated snapshot missing fields: " + ", ".join(missing))
        published = self.store.publish_snapshot(
            recalculated_snapshot, actor, operation_id
        )
        return {"status": "published", "snapshot": published}

    def get_audit_report(self, limit: int = 50) -> dict[str, Any]:
        self._require_operator()
        return self.store.audit_report(limit)
