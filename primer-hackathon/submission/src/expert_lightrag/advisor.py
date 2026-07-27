import json
import importlib.util
from pathlib import Path
import re
from typing import Any, Callable


BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_PATH = BASE_DIR / "knowledge_base.json"
PRINCIPLES_PATH = BASE_DIR / "investor_principles.json"


def _load_knowledge() -> list[dict[str, Any]]:
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def _load_principles() -> list[dict[str, Any]]:
    with PRINCIPLES_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def _contains_keyword(text: str, keywords: list[str]) -> bool:
    normalized = text.lower()
    return any(keyword.lower() in normalized for keyword in keywords)


def _risk_level(score: int) -> str:
    if score >= 70:
        return "높음"
    if score >= 40:
        return "보통"
    return "낮음"


def analyze_note(note: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    context = context or {}
    category = str(context.get("category", "메모"))
    profile_text = " ".join(str(value) for value in context.values())
    target_text = f"{category} {note} {profile_text}"

    matched = [
        item for item in _load_knowledge()
        if _contains_keyword(target_text, item.get("keywords", []))
    ]

    if not matched:
        matched = [_load_knowledge()[3]]

    score = min(sum(int(item["risk_weight"]) for item in matched), 100)

    emotion_signals: list[str] = []
    evidence_sentences: list[str] = []
    questions: list[str] = []
    guidance: list[str] = []
    memory_tags: list[str] = []

    for item in matched:
        emotion_signals.extend(item["emotion_signals"])
        evidence_sentences.append(item["evidence_template"])
        questions.extend(item["questions"])
        guidance.append(item["guidance"])
        memory_tags.append(item["memory_tag"])

    return {
        "input_note": note,
        "category": category,
        "fomo_risk": {
            "score": score,
            "level": _risk_level(score),
        },
        "matched_expert_checks": [
            {"id": item["id"], "title": item["title"]} for item in matched
        ],
        "emotion_signals": list(dict.fromkeys(emotion_signals))[:5],
        "evidence_sentences": evidence_sentences[:4],
        "pre_investment_questions": list(dict.fromkeys(questions))[:5],
        "hold_or_review_guidance": list(dict.fromkeys(guidance))[:3],
        "future_decision_memory_tags": list(dict.fromkeys(memory_tags)),
    }


def _fallback_principle_search(query: str, limit: int) -> list[dict[str, Any]]:
    normalized = query.lower()
    ranked: list[tuple[int, int, dict[str, Any]]] = []
    for index, principle in enumerate(_load_principles()):
        score = sum(
            2 if keyword.lower() in normalized else 0
            for keyword in principle.get("keywords", [])
        )
        if principle["investor"] in {"찰리 멍거", "하워드 막스", "벤저민 그레이엄"}:
            score += 1
        ranked.append((score, -index, principle))
    ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [dict(item[2], relevance=item[0]) for item in ranked[:limit]]


def retrieve_market_principles(
    query: str,
    limit: int = 3,
    lightrag_search: Callable[[str, int], list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Keep a LightRAG-compatible boundary with a deterministic local fallback."""
    if not query.strip():
        raise ValueError("query is required")
    limit = max(1, min(int(limit), 5))

    if lightrag_search is not None:
        try:
            results = lightrag_search(query, limit)
            if results:
                return {
                    "backend": "lightrag",
                    "fallback_used": False,
                    "principles": results[:limit],
                }
        except Exception:
            pass

    available = importlib.util.find_spec("lightrag") is not None
    return {
        "backend": "deterministic-fallback",
        "fallback_used": True,
        "lightrag_dependency_available": available,
        "principles": _fallback_principle_search(query, limit),
    }


def _search_terms(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[0-9A-Za-z가-힣]+", text.lower())
        if len(token) > 1
    }


def retrieve_personal_notes(
    query: str,
    notes: list[dict[str, Any]],
    limit: int = 10,
    lightrag_search: Callable[[str, list[dict[str, Any]], int], list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Search only the caller-provided private notes through a LightRAG-compatible boundary."""
    if not query.strip():
        raise ValueError("query is required")
    limit = max(1, min(int(limit), 20))

    if lightrag_search is not None:
        try:
            results = lightrag_search(query, notes, limit)
            if results:
                return {
                    "backend": "lightrag",
                    "fallback_used": False,
                    "records": results[:limit],
                }
        except Exception:
            pass

    query_terms = _search_terms(query)
    ranked: list[tuple[int, int, dict[str, Any]]] = []
    for index, note in enumerate(notes):
        searchable = " ".join(
            [
                str(note.get("market", "")),
                str(note.get("lens", "")),
                str(note.get("note", "")),
                json.dumps(note.get("market_snapshot", {}), ensure_ascii=False),
            ]
        )
        note_terms = _search_terms(searchable)
        overlap = len(query_terms & note_terms)
        phrase_bonus = 3 if query.lower() in searchable.lower() else 0
        ranked.append((overlap * 2 + phrase_bonus, -index, note))

    ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
    matched = [dict(item[2], relevance=item[0]) for item in ranked if item[0] > 0]
    return {
        "backend": "deterministic-fallback",
        "fallback_used": True,
        "lightrag_dependency_available": importlib.util.find_spec("lightrag") is not None,
        "records": matched[:limit],
    }


if __name__ == "__main__":
    sample_path = BASE_DIR.parent / "examples" / "sample_input.json"
    with sample_path.open("r", encoding="utf-8") as file:
        sample = json.load(file)

    result = analyze_note(
        note=sample["note"],
        context=sample.get("context", {}),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
