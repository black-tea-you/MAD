"""
Merge category JSON files into a single numbered dataset (id 1..N).

Order is fixed for reproducible ids: CREATION, DEBUGGING, EXPLORATION, FOLLOW_UP,
HARD_SET, REFINEMENT, SETTING.

Run (repo root):
  uv run python scripts/data/dataset_conversation/merge_intent_datasets.py
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "data" / "dataset_conversation"

ORDER = [
    "CREATION.json",
    "DEBUGGING.json",
    "EXPLORATION.json",
    "FOLLOW_UP.json",
    "HARD_SET.json",
    "REFINEMENT.json",
    "SETTING.json",
]


def main() -> None:
    base = DATA_DIR
    out: list[dict] = []
    nid = 1
    for name in ORDER:
        path = base / name
        if not path.exists():
            raise FileNotFoundError(path)
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
        for row in rows:
            if "text" not in row or "intent" not in row:
                continue
            out.append(
                {
                    "id": nid,
                    "text": row["text"],
                    "intent": row["intent"],
                    "source": name,
                }
            )
            nid += 1
    dest = base / "all_intents_numbered.json"
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(out)} rows to {dest}")


if __name__ == "__main__":
    main()
