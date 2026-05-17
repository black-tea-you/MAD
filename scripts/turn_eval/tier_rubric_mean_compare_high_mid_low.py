"""
Compare mean rubric scores (r1–r3 average) across high/mid/low Turn_eval batches.

Alignment: same dialogue index (JSONL line order 0..4) and same turn index (1..4).
Gold intents are identical across the three JSONLs for each (di, tn) — verified.

Buckets:
  - strict: (di, tn) where high, mid, low each have predicted_intent == gold on all 3 repeats.
  - mismatch: all other slots (any tier, any repeat: pred != gold).

Per repeat rubric scalar: mean of numeric values in rubric_breakdown for that row.
Per slot tier: mean of scalars over repeats 1..3.

Run from repo root: uv run python scripts/turn_eval/tier_rubric_mean_compare_high_mid_low.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from statistics import mean

ROOT = Path("Optimized/2026-04-19")
TIER = {
    "high": ("te_022247_high_r3_gemini_high_data", Path("data/NEW_MT_BENCH/high_data.jsonl")),
    "mid": ("te_025034_mid_r3_gemini_mid_data", Path("data/NEW_MT_BENCH/mid_data.jsonl")),
    "low": ("te_024203_low_r3_gemini_low_data", Path("data/NEW_MT_BENCH/low_data.jsonl")),
}


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def seed_order(p: Path) -> list[str]:
    return [rec["meta"]["seed_id"] for rec in load_jsonl(p)]


def parse_di_tn(row: dict, seed_to_di: dict[str, int]) -> tuple[int, int] | None:
    src = (row.get("source") or "").strip()
    if ":" not in src:
        return None
    key = src.split(":", 1)[1].strip()
    if key not in seed_to_di:
        return None
    m = re.search(r"#t(\d+)", row.get("id") or "")
    if not m:
        return None
    return seed_to_di[key], int(m.group(1))


def rubric_scalar(row: dict) -> float | None:
    p = row.get("parsed")
    rb = p.get("rubric_breakdown") if isinstance(p, dict) else None
    if not isinstance(rb, dict):
        rb = row.get("rubric_breakdown")
    if not isinstance(rb, dict) or not rb:
        return None
    vals = [float(v) for v in rb.values() if isinstance(v, (int, float))]
    return sum(vals) / len(vals) if vals else None


def slot_maps(tier: str) -> dict[int, dict[tuple[int, int], dict]]:
    prefix, jpath = TIER[tier]
    seeds = seed_order(jpath)
    mp = {s: i for i, s in enumerate(seeds)}
    out: dict[int, dict[tuple[int, int], dict]] = {}
    for rep in (1, 2, 3):
        rows = json.loads((ROOT / f"{prefix}_r{rep}" / "turn_eval_runs.json").read_text(encoding="utf-8"))
        m: dict[tuple[int, int], dict] = {}
        for row in rows:
            pos = parse_di_tn(row, mp)
            if pos:
                m[pos] = row
        out[rep] = m
    return out


def main() -> None:
    H = load_jsonl(TIER["high"][1])
    for di in range(5):
        for ti in range(4):
            gh = H[di]["meta"]["intent_gold"][ti]["intent"]
            for tname, (_, jp) in TIER.items():
                if tname == "high":
                    continue
                o = load_jsonl(jp)
                assert gh == o[di]["meta"]["intent_gold"][ti]["intent"], (di, ti, tname)

    sm = {t: slot_maps(t) for t in TIER}
    slots = []
    for di in range(5):
        for tn in range(1, 5):
            gold = H[di]["meta"]["intent_gold"][tn - 1]["intent"]
            info: dict = {}
            for tier in TIER:
                reps = []
                bad = False
                for rep in (1, 2, 3):
                    row = sm[tier][rep][(di, tn)]
                    pred = row.get("predicted_intent")
                    if pred != gold:
                        bad = True
                    reps.append({"pred": pred, "scalar": rubric_scalar(row)})
                info[tier] = {"bad": bad, "reps": reps}
            slots.append(((di, tn), gold, info))

    strict = [s for s in slots if not any(s[2][t]["bad"] for t in TIER)]
    mismatch = [s for s in slots if any(s[2][t]["bad"] for t in TIER)]

    def tmean(info: dict, tier: str) -> float | None:
        xs = [r["scalar"] for r in info[tier]["reps"] if r["scalar"] is not None]
        return mean(xs) if xs else None

    def gmean(rows: list) -> dict[str, float | None]:
        acc = {t: [] for t in TIER}
        for _pos, _gold, info in rows:
            for t in TIER:
                m = tmean(info, t)
                if m is not None:
                    acc[t].append(m)
        return {t: mean(acc[t]) if acc[t] else None for t in TIER}

    print("strict", len(strict), "mismatch", len(mismatch))
    print("grand strict", gmean(strict))
    print("grand mismatch", gmean(mismatch))
    print("grand all", gmean(strict + mismatch))


if __name__ == "__main__":
    main()
