#!/usr/bin/env python3
"""
LangGraph repeat=3 배치(te_batch_*)에서 consistency_rubrics_only.json +
각 회차 turn_eval_runs.json을 읽어 .maestro 스타일 루브릭 변동 분석 MD를 생성한다.

예:
  uv run python scripts/turn_eval/write_langgraph_repeat3_rubric_report.py \\
    --batch-dir Optimized/2026-04-19/te_batch_221547_high_r3_gemini_high_data \\
    --out .maestro/reports/2026-04-20/turn_eval_langgraph_repeat3_high_data_rubric_analysis.md
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def _short_sample_id(full_id: str) -> str:
    m = re.search(r"(S\d{3})#.*#(t\d+)", full_id)
    if m:
        return f"{m.group(1)} …#{m.group(2)}"
    m2 = re.search(r"(smoke-\d+)#.*#(t\d+)", full_id)
    if m2:
        return f"{m2.group(1)} …#{m2.group(2)}"
    return full_id[:56] + ("…" if len(full_id) > 56 else "")


def _fmt_rubric(bd: dict | None) -> str:
    if bd is None:
        return "(파싱 실패/None)"
    keys = sorted(bd.keys(), key=lambda x: (x[0], int(x[1:])))
    return ",".join(f"{k}:{bd[k]}" for k in keys)


def _load_run_rows_by_id(run_dir: Path) -> dict[str, dict]:
    p = run_dir / "turn_eval_runs.json"
    with open(p, encoding="utf-8") as f:
        rows = json.load(f)
    return {str(r["id"]): r for r in rows}


def _intent_stats(run_dirs: list[Path], all_ids: list[str]) -> tuple[int, int, int]:
    """Returns (all_3_match_gold, any_mismatch, pred_intent_varied_turns)."""
    by_run = [_load_run_rows_by_id(d) for d in run_dirs]
    all3 = 0
    any_m = 0
    pred_var = 0
    for iid in all_ids:
        gold = by_run[0][iid].get("intent")
        preds = [by_run[j][iid].get("predicted_intent") for j in range(len(by_run))]
        if all(p == gold for p in preds):
            all3 += 1
        if any(p != gold for p in preds):
            any_m += 1
        if len({p for p in preds}) > 1:
            pred_var += 1
    return all3, any_m, pred_var


def _max_min_ge2_for_sample(bds: list[dict | None]) -> list[tuple[str, int, list[int]]]:
    """Return [(Rkey, span, values), ...] where span>=2 for keys present in at least 2 numeric dicts."""
    keys: set[str] = set()
    for x in bds:
        if isinstance(x, dict):
            keys |= set(x.keys())
    out: list[tuple[str, int, list[int]]] = []
    for k in sorted(keys, key=lambda x: (x[0], int(x[1:]))):
        vals: list[int] = []
        for x in bds:
            if isinstance(x, dict) and k in x:
                try:
                    vals.append(int(x[k]))
                except (TypeError, ValueError):
                    continue
        if len(vals) >= 2 and max(vals) - min(vals) >= 2:
            out.append((k, max(vals) - min(vals), vals))
    return out


def _rel_path(path: Path, root: Path | None) -> str:
    path = path.resolve()
    if root is None:
        return path.as_posix()
    root = root.resolve()
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def build_markdown(
    *,
    batch_dir: Path,
    report_title_date: str,
    compare_batch_note: str | None = None,
    repo_root: Path | None = None,
) -> str:
    batch_dir = batch_dir.resolve()
    cr_path = batch_dir / "consistency_rubrics_only.json"
    with open(cr_path, encoding="utf-8") as f:
        cr = json.load(f)

    meta_path = batch_dir / "batch_meta.json"
    run_dirs: list[Path] = []
    if meta_path.is_file():
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        run_dirs = [Path(p) for p in meta.get("run_dirs", [])]
    else:
        raise SystemExit(f"batch_meta.json 없음: {meta_path}")

    r1 = run_dirs[0]
    run_meta_path = r1 / "run_meta.json"
    eval_model = "?"
    seed = cr.get("sample_seed", "?")
    mt_jsonl = ""
    mt_mode = ""
    test_tag = ""
    if run_meta_path.is_file():
        with open(run_meta_path, encoding="utf-8") as f:
            rm = json.load(f)
        eval_model = str(rm.get("eval_model", "?"))
        seed = rm.get("sample_seed", seed)
        mt_jsonl = str(rm.get("mt_jsonl", ""))
        mt_mode = str(rm.get("mt_sample_mode", ""))
        # output_dir stem encodes time; test name from parent folder
    batch_name = batch_dir.name
    # infer dataset stem from first path component of mt_jsonl
    ds = Path(mt_jsonl).stem if mt_jsonl else "(unknown)"

    by = cr["by_sample_id"]
    all_ids = sorted(by.keys())
    total = len(all_ids)
    summ = cr["summary"]
    identical_n = summ["rubric_identical_across_all_runs"]
    varied_n = summ["rubric_varied_across_runs"]

    all3_gold, any_mismatch, pred_var = _intent_stats(run_dirs, all_ids)

    lines: list[str] = []
    lines.append(f"# LangGraph repeat=3 — {ds} 루브릭 변동 분석 ({report_title_date})")
    lines.append("")
    lines.append("## 출처")
    lines.append("")
    rel_batch = _rel_path(batch_dir, repo_root)
    lines.append(f"- 배치: `{rel_batch}/`")
    lines.append("- 근거 JSON: `consistency_rubrics_only.json` (`rubric_breakdown`만 r1/r2/r3 회차 비교)")
    if mt_jsonl:
        lines.append(f"- 데이터: `{_rel_path(Path(mt_jsonl), repo_root)}`")
    lines.append(
        f"- 파이프라인: `run_turn_eval_langgraph.py`, `sample_seed={seed}`, `repeat=3`, "
        f"`max_concurrent=5`, `mt_sample_mode={mt_mode or '?'}`"
    )
    lines.append(f"- 평가 모델: `run_meta.json`의 `eval_model` = **`{eval_model}`**")
    lines.append("")

    lines.append("## 요약 지표")
    lines.append("")
    lines.append("| 지표 | 값 |")
    lines.append("|------|-----|")
    lines.append(f"| 비교 대상 턴 수 | {total} |")
    lines.append(f"| 3회 모두 동일 (`all_runs_identical`) | **{identical_n} / {total}** |")
    lines.append(f"| 회차 간 차이 있음 | **{varied_n} / {total}** |")
    lines.append("")
    lines.append(
        "> 골드 `intent` 열은 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**(Node1)에 맞춰진 "
        "`rubric_breakdown`이다. 의도가 회차마다 달라지면 허용 루브릭 집합 자체가 달라질 수 있다."
    )
    lines.append("")

    lines.append("## 골드 `intent` vs `predicted_intent` (Node1)")
    lines.append("")
    lines.append(
        f"- 근거: 각 회차 `{r1.name}/turn_eval_runs.json` 등 — 레코드 필드 `intent`(골드)와 `predicted_intent`."
    )
    lines.append("")
    lines.append("| 지표 | 값 |")
    lines.append("|------|-----|")
    lines.append(f"| 3회 모두 골드와 동일 | **{all3_gold} / {total}** |")
    lines.append(f"| 한 회차라도 골드 ≠ 예측 | **{any_mismatch} / {total}** |")
    lines.append(f"| 회차 간 `predicted_intent` 자체가 바뀐 턴 | **{pred_var} / {total}** |")
    lines.append("")

    # Mismatch table (only if any)
    mismatch_rows: list[tuple[str, str, list[str]]] = []
    by_run = [_load_run_rows_by_id(d) for d in run_dirs]
    for iid in all_ids:
        gold = by_run[0][iid].get("intent", "")
        preds = [str(by_run[j][iid].get("predicted_intent", "")) for j in range(len(by_run))]
        if gold != preds[0] or preds[0] != preds[1] or preds[1] != preds[2]:
            mismatch_rows.append((_short_sample_id(iid), str(gold), preds))
    if mismatch_rows:
        lines.append("| 샘플 (short) | 골드 | r1 | r2 | r3 |")
        lines.append("|--------------|------|----|----|-----|")
        for sid, gold, preds in sorted(mismatch_rows):
            lines.append(f"| {sid} | {gold} | {preds[0]} | {preds[1]} | {preds[2]} |")
        lines.append("")
    else:
        lines.append(
            "이번 배치에서는 **20/20 턴 모두** 3회 `predicted_intent`가 골드와 일치했고, 회차 간 의도 표기도 변하지 않았다."
        )
        lines.append("")

    lines.append("## 루브릭: 동일 R키 기준 회차 간 점수 차이 ≥2")
    lines.append("")
    ge2_global: list[tuple[str, str, str, list[int], int]] = []
    for sid, v in by.items():
        bds = v.get("rubric_breakdowns") or []
        intent = v.get("intent", "")
        for k, span, vals in _max_min_ge2_for_sample(list(bds)):
            ge2_global.append((_short_sample_id(sid), intent, k, vals, span))
    if ge2_global:
        lines.append(
            "각 턴·각 `R1`–`R4` 키에 대해 r1·r2·r3 점수의 **max − min**이 **2 이상**인 경우만 기록한다."
        )
        lines.append("")
        lines.append("| 샘플 id (gold intent) | 키 | 값(r1→r3) | max−min |")
        lines.append("|------------------------|-----|------------|---------|")
        for sid, intent, k, vals, span in sorted(ge2_global):
            vv = ",".join(str(x) for x in vals)
            lines.append(f"| {sid} ({intent}) | **{k}** | {vv} | **{span}** |")
        lines.append("")
    else:
        lines.append("해당 없음 (이번 배치에서는 동일 R키 기준 **max−min ≥ 2**인 케이스가 없거나, 누락 회차로 비교 불가).")
        lines.append("")

    lines.append(f"## 회차 간 루브릭이 달랐던 턴 ({varied_n}개)")
    lines.append("")
    lines.append("| 샘플 id (gold intent) | r1 | r2 | r3 | 비고 |")
    lines.append("|------------------------|----|----|-----|------|")
    varied = [(k, v) for k, v in by.items() if not v.get("all_runs_identical")]
    for sid, v in sorted(varied, key=lambda x: x[0]):
        intent = v.get("intent", "")
        bds = v.get("rubric_breakdowns") or []
        f0, f1, f2 = (_fmt_rubric(bds[i] if i < len(bds) else None) for i in range(3))
        notes: list[str] = []
        if any(bds[i] is None for i in range(len(bds))):
            notes.append("일부 회차 `rubric_breakdown` 없음(Node2 파싱 실패)")
        for k, span, vals in _max_min_ge2_for_sample(list(bds)):
            notes.append(f"**{k}** max−min={span} ({','.join(map(str, vals))})")
        note = "; ".join(notes) if notes else "회차별 ±1 등 소폭 변동"
        lines.append(f"| {_short_sample_id(sid)} ({intent}) | {f0} | {f1} | {f2} | {note} |")
    lines.append("")

    lines.append(f"## 3회 모두 동일했던 턴 ({identical_n}개)")
    lines.append("")
    ident = sorted([k for k, v in by.items() if v.get("all_runs_identical")])
    for sid in ident:
        lines.append(f"- {_short_sample_id(sid)} ({by[sid].get('intent', '')})  ")
    lines.append("")

    if compare_batch_note:
        lines.append("## 이전 배치와의 대략적 비교")
        lines.append("")
        lines.append(compare_batch_note)
        lines.append("")

    lines.append("## 해석 (간단)")
    lines.append("")
    lines.append(
        "1. Node1이 **골드와 3회 모두 일치**하면, 루브릭 변동은 **Node2 앵커 적용·요약(Context) 차이**에서 주로 발생한다."
    )
    lines.append(
        "2. `rubric_breakdown`이 `None`인 회차가 있으면 consistency 표에서도 해당 키 비교가 왜곡될 수 있으므로, "
        "`turn_eval_runs_raw`와 Node2 원문을 함께 본다."
    )
    lines.append(
        "3. FOLLOW_UP(R4 단일)은 회차에 따라 3~5로 흔들리기 쉬우니, 리포트의 **≥2** 절과 병행해 읽는 것이 좋다."
    )
    lines.append("")

    lines.append("## 관련 파일")
    lines.append("")
    for d in run_dirs:
        lines.append(f"- `{_rel_path(d, repo_root)}/turn_eval_runs.json`")
    lines.append(f"- `{rel_batch}/consistency_report.json`")
    lines.append(f"- `{rel_batch}/consistency_rubrics_only.json`")
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="repeat=3 루브릭 변동 분석 MD 생성")
    ap.add_argument(
        "--batch-dir",
        type=Path,
        required=True,
        help="te_batch_* 폴더 (consistency_rubrics_only.json 포함)",
    )
    ap.add_argument(
        "--out",
        type=Path,
        required=True,
        help="출력 마크다운 경로",
    )
    ap.add_argument(
        "--report-date",
        default="",
        help="제목 괄호에 넣을 날짜 (예: 2026-04-20). 비우면 오늘 날짜 미사용 → 'generated'",
    )
    ap.add_argument(
        "--compare-md",
        type=Path,
        default=None,
        help="선택: 이전 배치 요약 비교용 자유 텍스트를 담은 파일",
    )
    ap.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="출처·관련 파일 경로를 이 루트 기준 상대 경로로 쓸 때 사용 (기본: 현재 디렉터리)",
    )
    args = ap.parse_args()
    compare_note: str | None = None
    if args.compare_md and args.compare_md.is_file():
        compare_note = args.compare_md.read_text(encoding="utf-8").strip()

    title_date = args.report_date.strip() or "generated"
    md = build_markdown(
        batch_dir=args.batch_dir,
        report_title_date=title_date,
        compare_batch_note=compare_note,
        repo_root=args.repo_root,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
