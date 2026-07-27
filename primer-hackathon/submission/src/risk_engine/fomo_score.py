import json
from pathlib import Path
import sys


CURRENT_DIR = Path(__file__).resolve().parent
SRC_DIR = CURRENT_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from server.scoring import reflect_on_decision


def calculate_fomo_score(user_input: dict) -> dict:
    note = user_input.get("note") or user_input.get("reason") or ""
    context = user_input.get("context", user_input)
    reflection = reflect_on_decision(note=note, context=context)
    return {
        "score": reflection["fomo_risk"]["score"],
        "level": reflection["fomo_risk"]["level"],
        "signals": reflection["emotion_signals"],
        "suggestions": reflection["hold_or_review_guidance"],
        "reflection": reflection,
    }


if __name__ == "__main__":
    sample_path = SRC_DIR / "examples" / "sample_input.json"
    with sample_path.open("r", encoding="utf-8") as file:
        sample_input = json.load(file)

    result = calculate_fomo_score(sample_input)
    print(json.dumps(result, ensure_ascii=False, indent=2))
