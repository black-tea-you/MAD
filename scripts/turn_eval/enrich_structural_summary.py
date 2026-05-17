"""Merge tier/rubric gold aggregates into structural_summary.json from turn_eval_runs.json.

Usage (repo root):
  uv run python scripts/turn_eval/enrich_structural_summary.py Optimized/2026-04-16/te_025649_high_data_r1

Use after older LangGraph runs that omitted tier_score_alignment / rubric_gold_vs_model.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(
            "Usage: uv run python scripts/turn_eval/enrich_structural_summary.py <turn_eval_out_dir>"
        )
    d = Path(sys.argv[1]).resolve()
    runs_path = d / "turn_eval_runs.json"
    ss_path = d / "structural_summary.json"
    if not runs_path.is_file():
        raise SystemExit(f"Missing {runs_path}")
    if not ss_path.is_file():
        raise SystemExit(f"Missing {ss_path}")

    runs = json.loads(runs_path.read_text(encoding="utf-8"))
    structural_summary = json.loads(ss_path.read_text(encoding="utf-8"))

    from run_turn_eval_mad_optimizer import apply_gold_aggregates_to_summary

    apply_gold_aggregates_to_summary(runs, structural_summary)
    ss_path.write_text(
        json.dumps(structural_summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Updated {ss_path}")


if __name__ == "__main__":
    main()
