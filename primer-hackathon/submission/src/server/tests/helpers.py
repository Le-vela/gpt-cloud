from __future__ import annotations

from pathlib import Path

from server.data import DataStore


SAMPLE_SNAPSHOT = {
    "snapshot_id": "test-market-1",
    "as_of": "2026-07-10T15:30:00+09:00",
    "source": "test-feed",
    "markets": {
        "KOSPI": {
            "index": 3186.42,
            "change_percent": 2.4,
            "advance_ratio": 0.76,
            "volatility_percent": 1.8,
            "turnover_surge_ratio": 1.9,
            "news_heat": 82,
        },
        "KOSDAQ": {
            "index": 812.17,
            "change_percent": -1.1,
            "advance_ratio": 0.41,
            "volatility_percent": 2.1,
            "turnover_surge_ratio": 1.6,
            "news_heat": 68,
        },
    },
}


def make_store(path: Path) -> DataStore:
    store = DataStore(path)
    store._atomic_write(
        store.public_path,
        {"current": SAMPLE_SNAPSHOT, "history": []},
    )
    store._atomic_write(store.reflections_path, [])
    store._atomic_write(store.market_notes_path, [])
    store._atomic_write(store.audit_path, [])
    return store
