"""Copy turn_eval prompt files into config4all.json."""
from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    base = Path(__file__).resolve().parent
    cfg_path = base / "config4all.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["turn_eval_prompt"] = (base / "turn_eval_prompt.txt").read_text(encoding="utf-8")
    joint_path = base / "turn_eval_joint_intent_prompt.txt"
    if joint_path.is_file():
        cfg["turn_eval_joint_prompt"] = joint_path.read_text(encoding="utf-8")
    intent_only_path = base / "turn_eval_intent_only_prompt.txt"
    if intent_only_path.is_file():
        cfg["turn_eval_intent_only_prompt"] = intent_only_path.read_text(encoding="utf-8")
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=4), encoding="utf-8")
    print(f"Updated {cfg_path} with turn_eval_prompt")
    if joint_path.is_file():
        print(f"  + turn_eval_joint_prompt from {joint_path.name}")
    if intent_only_path.is_file():
        print(f"  + turn_eval_intent_only_prompt from {intent_only_path.name}")


if __name__ == "__main__":
    main()
