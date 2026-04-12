"""Turn_eval low/mid/high: dialogue-grouped R1–R4 + gold vs predicted intent audit.

Run: uv run python scripts/_gen_turn_eval_tier_dialogue_audit.py
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOW = ROOT / "Optimized/N4_turn_eval_20260412_223026/turn_eval_runs.json"
MID = ROOT / "Optimized/2026-04-12/te_231353/turn_eval_runs.json"
HIGH = ROOT / "Optimized/2026-04-13/te_005808/turn_eval_runs.json"
REPORT = ROOT / ".maestro/reports/2026-04-12/turn_eval_low_mid_high_tier_audit.md"

_ID_TAIL = re.compile(r"^(.+)#(t\d+)$")


def load_runs(p: Path) -> list:
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cell(rb: dict | None, k: str) -> str:
    if not isinstance(rb, dict):
        return "—"
    v = rb.get(k)
    return str(v) if v is not None else "—"


def parse_id(rid: str) -> tuple[str, str]:
    """Split `...#tN` (expand_mt_records) even when dialogue id contains `#`."""
    m = _ID_TAIL.match(rid)
    if m:
        return m.group(1), m.group(2)
    if "#" in rid:
        a, b = rid.split("#", 1)
        return a, b
    return rid, ""


def turn_order(turn: str) -> int:
    if turn.startswith("t") and turn[1:].isdigit():
        return int(turn[1:])
    return 999


def group_by_dialogue(runs: list) -> dict[str, list]:
    g: dict[str, list] = defaultdict(list)
    for r in runs:
        dlg, _ = parse_id(r.get("id", ""))
        g[dlg].append(r)
    for dlg in g:
        g[dlg].sort(key=lambda x: turn_order(parse_id(x.get("id", ""))[1]))
    return dict(sorted(g.items()))


def match_cell(r: dict) -> str:
    im = r.get("intent_match")
    if im is True:
        return "예"
    if im is False:
        return "**아니오**"
    g = r.get("intent") or ""
    p = r.get("predicted_intent") or ""
    if g and p:
        return "예" if g == p else "**아니오**"
    return "—"


def is_mismatch(r: dict) -> bool:
    im = r.get("intent_match")
    if im is True:
        return False
    if im is False:
        return True
    g = r.get("intent") or ""
    p = r.get("predicted_intent") or ""
    return bool(g and p and g != p)


def rel_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def section_dialogue_tables(bench_name: str, jsonl: str, path: Path, runs: list) -> list[str]:
    lines: list[str] = []
    lines.append(f"## {bench_name}")
    lines.append("")
    lines.append(f"- JSONL: `data/NEW_MT_BENCH/{jsonl}` · 산출물: `{rel_path(path)}`")
    lines.append("")
    grouped = group_by_dialogue(runs)
    for dlg in sorted(grouped.keys()):
        lines.append(f"### 대화 `{dlg}`")
        lines.append("")
        lines.append(
            "| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |"
        )
        lines.append("|:---|:---|:---|:---|----|----|----|----|")
        for r in grouped[dlg]:
            _, turn = parse_id(r.get("id", ""))
            turn_disp = turn or "—"
            gint = r.get("intent") or "—"
            pred = r.get("predicted_intent") or "—"
            mc = match_cell(r)
            rb = (r.get("parsed") or {}).get("rubric_breakdown") or {}
            lines.append(
                f"| {turn_disp} | {gint} | {pred} | {mc} "
                f"| {cell(rb, 'R1')} | {cell(rb, 'R2')} | {cell(rb, 'R3')} | {cell(rb, 'R4')} |"
            )
        lines.append("")
    return lines


def section_intent_mismatches(label: str, runs: list) -> list[str]:
    lines: list[str] = []
    bad = [r for r in runs if is_mismatch(r)]
    lines.append(f"### 원본(gold) intent vs 모델 불일치 — {label}")
    lines.append("")
    if not bad:
        lines.append("(불일치 없음)")
        lines.append("")
        return lines
    lines.append(
        "모델이 **스스로 고른** `predicted_intent`가 데이터의 gold `intent`(원본 라벨)와 다른 턴이다."
    )
    lines.append("")
    lines.append("| id | gold intent | predicted |")
    lines.append("|:---|:---|:---|")
    for r in sorted(bad, key=lambda x: x.get("id", "")):
        lines.append(
            f"| {r.get('id', '')} | {r.get('intent', '—')} | {r.get('predicted_intent', '—')} |"
        )
    lines.append("")
    return lines


def main() -> None:
    low_r = load_runs(LOW)
    mid_r = load_runs(MID)
    high_r = load_runs(HIGH)

    out: list[str] = []
    out.append("# Turn_eval low / mid / high — 대화별 R1–R4 및 의도 일치 검사")
    out.append("")
    out.append(
        "**low**·**mid**는 `smoke-00X#tY` id를 쓰지만 **대화 본문이 서로 다른** 벤치이다. "
        "**high**는 `preset_grid_20_strict_senior_allhigh_v3.jsonl`에서 **`::strict_rules` 그리드만** 골라 "
        "`run_high_strict_rules5_20turn.jsonl`(대화 5·턴 4·의도 시퀀스 SETTING→CREATION→REFINEMENT→FOLLOW_UP)로 맞춘 서브셋이다. "
        "대화 id는 프리셋 `seed_id` 문자열이다."
    )
    out.append("")
    out.append("- **의도 일치**: joint Turn_eval에서 `intent_match`가 true이거나, gold와 `predicted_intent` 문자열이 같을 때.")
    out.append("- **루브릭**: 해당 턴의 `predicted_intent`에 맞게 채점된 축만 채워지며, 쓰이지 않는 축은 `—`.")
    out.append("")
    out.extend(
        section_dialogue_tables(
            "Low 벤치 (tier gold: low)", "run_seed_s001_s005_all_low.jsonl", LOW, low_r
        )
    )
    out.extend(section_intent_mismatches("Low", low_r))
    out.extend(
        section_dialogue_tables(
            "Mid 벤치 (tier gold: mid)", "run_mid_gold5_medium_fewshot.jsonl", MID, mid_r
        )
    )
    out.extend(section_intent_mismatches("Mid", mid_r))
    out.extend(
        section_dialogue_tables(
            "High 벤치 (tier gold: high, strict_rules 그리드만)",
            "run_high_strict_rules5_20turn.jsonl",
            HIGH,
            high_r,
        )
    )
    out.extend(section_intent_mismatches("High", high_r))
    out.append("## 참고")
    out.append("")
    out.append("- 티어↔점수 정합: `docs/TURN_EVAL_SCORE_TIER_BANDS.md`")
    out.append(
        "- 의도 불일치가 난 턴에서는, 모델이 고른 의도에 맞춰 R1–R4가 채점되므로 "
        "**gold intent 기준 루브릭 셋**과는 다를 수 있다."
    )
    out.append(
        "- High Turn_eval 실행 시점의 시스템 프롬프트는 low/mid 당시와 다를 수 있다. "
        "동일 프롬프트 버전으로 맞춘 비교가 필요하면 세 벤치를 같은 `turn_eval_joint_prompt`로 재실행한다."
    )
    out.append(
        "- 이전에 보고에 넣었던 **그리드 혼합** high 서브셋(`run_high_preset5_20turn.jsonl`, `te_004404`)은 "
        "mid와 형식이 달라 **본 문서에서는 제외**하고, strict_rules만 모은 서브셋으로 대체했다."
    )

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
