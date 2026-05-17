"""
LangGraph Turn_eval — New entrypoint (replaces run_turn_eval_mad_optimizer.py).

Env vars (backwards-compatible with legacy runner):
  GEMINI_MODEL              — eval model for all LLM nodes
  TURN_EVAL_SAMPLE_SEED     — int, default 42
  TURN_EVAL_SAMPLE_SIZE     — int, default 20 (number of dialogues to sample)
  TURN_EVAL_REPEAT          — run the full graph N times per conversation, default 1
  TURN_EVAL_SKIP_MAD_CAMEL  — if 1/true: skip post-graph MAD/CAMEL
  TURN_EVAL_MT_JSONL        — path to multi-turn JSONL (required for LangGraph mode)
  TURN_EVAL_MT_SAMPLE_MODE  — random (default) | sequential
  TURN_EVAL_TEST_NAME       — optional label for output dirs
  TURN_EVAL_MAX_CONCURRENT  — max parallel graph runs (default 5, max 5)
  TURN_EVAL_LOG_GOLD_META_COVERAGE — if 1: per-dialogue `[GOLD_META] … tier_gold=R/N rubric_breakdown_gold=M/N` line (coverage of meta vs intent_gold turns).
  TURN_EVAL_STRICT_TIER_GOLD_META   — if 1: exit if any intent_gold turn lacks meta.tier_gold for that turn.
  TURN_EVAL_STRICT_RUBRIC_GOLD_META — if 1: exit if any intent_gold turn lacks rubric_breakdown_gold (or rubric_gold) on that intent_gold entry.

  Missing `tier_gold` for a turn always prints WARNING (data issue). Rubric gold gaps are silent unless LOG=1.

Gold meta source: MT JSONL `meta.tier_gold` → `tier_gold_map` → each run row `tier_gold`; `meta.intent_gold[].rubric_breakdown_gold` → `rubric_gold_map` → row `rubric_breakdown_gold`. These feed `apply_gold_aggregates_to_summary`, `build_summary_cards`, `build_turn_eval_digest_for_llm` (see docs/TURN_EVAL_MAD_CAMEL_PROMPTS.md §7).

Outputs:
  Same directory structure as legacy: Optimized/YYYY-MM-DD/te_HHMMSS(_tag)(_rN)/
  Consistency batch: Optimized/YYYY-MM-DD/te_batch_HHMMSS(_tag)/
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from run_baseline import MODEL_NAME, SLEEP_TIME

from code.graph.batch_runner import run_batch_sync
from code.graph.graph_builder import build_turn_eval_graph

# ── constants (matching legacy) ──────────────────────────────────────

NODE_NAME = "N4_turn_eval_langgraph"
OPTIMIZED_ROOT = Path("Optimized")
TURN_EVAL_RUN_DIR_PREFIX = "te"


# ── helper functions (ported from legacy) ────────────────────────────

def _env_bool(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def _safe_tag_part(s: str, *, max_len: int = 40) -> str:
    t = re.sub(r"[^A-Za-z0-9._-]+", "_", (s or "").strip()).strip("._-")
    return t[:max_len] if t else ""


def _safe_filename_part(s: str) -> str:
    t = re.sub(r"[^\w.\-]+", "_", (s or "").strip())
    return (t[:96] or "x").strip("._") or "x"


def turn_eval_run_out_dir(
    batch_id: str, *, repeat_index: int | None = None, run_tag: str = ""
) -> Path:
    date_part, time_part = batch_id.split("_", 1)
    y, m, d = date_part[:4], date_part[4:6], date_part[6:8]
    tag = _safe_tag_part(run_tag)
    tag_mid = f"_{tag}" if tag else ""
    suffix = f"_r{repeat_index}" if repeat_index is not None else ""
    return OPTIMIZED_ROOT / f"{y}-{m}-{d}" / f"{TURN_EVAL_RUN_DIR_PREFIX}_{time_part}{tag_mid}{suffix}"


def turn_eval_batch_out_dir(batch_id: str, *, run_tag: str = "") -> Path:
    date_part, time_part = batch_id.split("_", 1)
    y, m, d = date_part[:4], date_part[4:6], date_part[6:8]
    tag = _safe_tag_part(run_tag)
    tag_mid = f"_{tag}" if tag else ""
    return OPTIMIZED_ROOT / f"{y}-{m}-{d}" / f"{TURN_EVAL_RUN_DIR_PREFIX}_batch_{time_part}{tag_mid}"


_VALID_TIER_GOLD = frozenset({"high", "mid", "low"})


def _normalize_tier_gold(v: object) -> str | None:
    if v is None:
        return None
    s = str(v).strip().lower()
    if s == "medium":
        s = "mid"
    return s if s in _VALID_TIER_GOLD else None


_RUBRIC_KEY_RE = re.compile(r"^R[1-4]$", re.IGNORECASE)


def _normalize_rubric_dict(d: object) -> dict[str, int] | None:
    if not isinstance(d, dict) or not d:
        return None
    out: dict[str, int] = {}
    for k, v in d.items():
        kk = str(k).strip().upper()
        if not _RUBRIC_KEY_RE.match(kk):
            continue
        try:
            iv = int(v)
        except (TypeError, ValueError):
            continue
        if 1 <= iv <= 5:
            out[kk] = iv
    return out if out else None


def _enforce_mt_gold_meta(
    *,
    seed_id: str,
    intent_gold_list: list[dict],
    tier_gold_map: dict[int, str],
    rubric_gold_map: dict[str, dict],
) -> None:
    """Ensure meta tier/rubric coverage is explicit: optional strict exit; default summary log.

    ``meta.tier_gold`` and ``intent_gold[].rubric_breakdown_gold`` are the canonical sources
    (same as 레거시 ``expand_mt_records_to_eval_rows``). Downstream, every turn row gets
    ``tier_gold`` / ``rubric_breakdown_gold`` when present; ``finalize`` attaches
    ``tier_score_alignment`` / ``rubric_gold_vs_model`` for MAD 다이제스트·CAMEL.
    """
    if not intent_gold_list:
        return
    n = len(intent_gold_list)
    tier_ok = rubric_ok = 0
    missing_tier: list[object] = []
    missing_rubric: list[object] = []
    for ig in intent_gold_list:
        tn = ig.get("turn")
        if tn is None:
            continue
        itn = int(tn)
        tid = f"{seed_id}#t{tn}"
        if itn in tier_gold_map:
            tier_ok += 1
        else:
            missing_tier.append(tn)
        if tid in rubric_gold_map:
            rubric_ok += 1
        else:
            missing_rubric.append(tn)

    strict_tier = _env_bool("TURN_EVAL_STRICT_TIER_GOLD_META")
    strict_rubric = _env_bool("TURN_EVAL_STRICT_RUBRIC_GOLD_META")
    want_log = _env_bool("TURN_EVAL_LOG_GOLD_META_COVERAGE")

    if strict_tier and tier_ok < n:
        raise SystemExit(
            f"[GOLD_META] {seed_id}: meta.tier_gold가 모든 intent_gold 턴을 커버해야 합니다. "
            f"누락 turn={missing_tier}. (엄격 모드 끄기: TURN_EVAL_STRICT_TIER_GOLD_META 비움)"
        )
    if strict_rubric and rubric_ok < n:
        raise SystemExit(
            f"[GOLD_META] {seed_id}: 각 intent_gold 항목에 rubric_breakdown_gold(또는 rubric_gold)가 "
            f"필요합니다. 누락 turn={missing_rubric}. "
            f"(엄격 모드 끄기: TURN_EVAL_STRICT_RUBRIC_GOLD_META 비움)"
        )

    if missing_tier:
        print(
            f"WARNING [GOLD_META] {seed_id}: meta.tier_gold 없음 turn={missing_tier}",
            flush=True,
        )
    if want_log:
        extra = ""
        if rubric_ok < n:
            extra = f" | rubric 없음 turn {missing_rubric} (target vs actual 생략)"
        print(
            f"[GOLD_META] {seed_id}  tier_gold={tier_ok}/{n}  rubric_breakdown_gold={rubric_ok}/{n}{extra}",
            flush=True,
        )


# ── data loading ─────────────────────────────────────────────────────

def load_mt_jsonl(path: Path) -> list[dict]:
    out: list[dict] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def sample_mt_dialogue_records(
    rows: list[dict], k: int, seed: int, *, mode: str
) -> list[dict]:
    m = (mode or "random").strip().lower()
    if m not in ("random", "sequential"):
        raise ValueError(f"TURN_EVAL_MT_SAMPLE_MODE must be 'random' or 'sequential', got {mode!r}")
    if k >= len(rows):
        return list(rows)
    if m == "sequential":
        return list(rows[:k])
    return random.Random(seed).sample(rows, k)


def dialogue_to_graph_input(
    rec: dict,
    *,
    eval_model: str,
    sleep_time: float,
    repeat_index: int | None = None,
    batch_id: str = "",
    run_tag: str = "",
) -> dict:
    """Convert one MT JSONL dialogue record into a TurnEvalState initial dict."""
    conv = rec.get("conversations") or []
    meta = rec.get("meta") or {}
    seed_id = meta.get("seed_id", "unknown")

    intent_gold_list = []
    for ig in meta.get("intent_gold") or []:
        human_index = ig.get("human_index")
        if human_index is None or human_index < 0 or human_index >= len(conv):
            continue
        if conv[human_index].get("from") != "human":
            continue
        intent_gold_list.append({
            "turn": ig["turn"],
            "intent": (ig.get("intent") or "").strip().upper(),
            "human_index": human_index,
        })

    tier_gold_map: dict[int, str] = {}
    for tg in meta.get("tier_gold") or []:
        tn = tg.get("turn")
        if tn is None:
            continue
        tv = _normalize_tier_gold(tg.get("tier"))
        if tv:
            tier_gold_map[int(tn)] = tv

    rubric_gold_map: dict[str, dict] = {}
    for ig in meta.get("intent_gold") or []:
        rg = _normalize_rubric_dict(
            ig.get("rubric_breakdown_gold") or ig.get("rubric_gold")
        )
        if rg and ig.get("turn") is not None:
            rubric_gold_map[f"{seed_id}#t{ig['turn']}"] = rg

    _enforce_mt_gold_meta(
        seed_id=seed_id,
        intent_gold_list=intent_gold_list,
        tier_gold_map=tier_gold_map,
        rubric_gold_map=rubric_gold_map,
    )

    return {
        "conversation_id": seed_id,
        "conversations": conv,
        "intent_gold_list": intent_gold_list,
        "tier_gold_map": tier_gold_map,
        "rubric_gold_map": rubric_gold_map,
        "current_turn_idx": 0,
        "turns_total": len(intent_gold_list),
        "previous_summary": "(제공 없음)",
        "completed_turns": [],
        "eval_model": eval_model,
        "sleep_time": sleep_time,
        "repeat_index": repeat_index,
        "batch_id": batch_id,
        "run_tag": run_tag,
    }


# ── result saving (legacy-compatible) ────────────────────────────────

def save_run_results(
    out_dir: Path,
    state: dict,
    *,
    batch_id: str,
    seed: int,
    eval_model: str,
    meta_model: str,
    skip_mad_camel: bool,
    run_meta_extra: dict | None = None,
) -> None:
    """Save graph results in the same format as the legacy pipeline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    runs = state.get("completed_turns") or []

    # run_meta.json
    meta: dict = {
        "node": NODE_NAME,
        "timestamp": batch_id,
        "output_dir": str(out_dir).replace("\\", "/"),
        "sample_seed": seed,
        "sample_size": len(runs),
        "eval_model": eval_model,
        "meta_optimizer_model": meta_model,
        "skip_mad_camel": skip_mad_camel,
        "data_mode": "mt_jsonl",
        "prompt_variant": "langgraph_split",
        "pipeline": "langgraph",
    }
    if run_meta_extra:
        meta.update(run_meta_extra)
    with open(out_dir / "run_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    # turn_eval_runs_raw/ individual responses
    raw_dir = out_dir / "turn_eval_runs_raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for r in runs:
        sid = _safe_filename_part(str(r.get("id", "x")))
        intent_tag = _safe_filename_part(str(r.get("intent", "")))
        fname = f"id_{sid}_{intent_tag}.txt"
        raw_text = r.get("_raw_response") or ""
        (raw_dir / fname).write_text(raw_text, encoding="utf-8", newline="\n")
        r["raw_response_file"] = f"turn_eval_runs_raw/{fname}"

    # turn_eval_runs.json (strip internal keys)
    runs_for_json = []
    for r in runs:
        row = {k: v for k, v in r.items() if k != "_raw_response"}
        runs_for_json.append(row)
    with open(out_dir / "turn_eval_runs.json", "w", encoding="utf-8") as f:
        json.dump(runs_for_json, f, ensure_ascii=False, indent=2)

    # structural_summary.json
    structural = state.get("eval_result") or {}
    with open(out_dir / "structural_summary.json", "w", encoding="utf-8") as f:
        json.dump(structural, f, ensure_ascii=False, indent=2)

    # debate placeholders (MAD is run separately)
    with open(out_dir / "debate_transcript.json", "w", encoding="utf-8") as f:
        json.dump([], f)
    (out_dir / "debate_transcript.txt").write_text(
        "(langgraph — MAD별도실행)\n", encoding="utf-8"
    )
    debate_summary = {"skipped": True, "reason": "langgraph_pipeline"}
    with open(out_dir / "debate_result.json", "w", encoding="utf-8") as f:
        json.dump(debate_summary, f, ensure_ascii=False, indent=2)
    with open(out_dir / "raw_meta_optimizer_response.txt", "w", encoding="utf-8") as f:
        f.write("(langgraph — CAMEL별도실행)\n")
    with open(out_dir / "optimized_prompt.json", "w", encoding="utf-8") as f:
        json.dump(
            {"node": NODE_NAME, "meta_optimizer_model": meta_model,
             "reasoning": "", "original_prompt": "(langgraph split prompts)",
             "optimized_prompt": ""},
            f, ensure_ascii=False, indent=2,
        )

    print(f"Saved under {out_dir}/", flush=True)


# ── consistency report (for repeat runs) ─────────────────────────────

def build_consistency_report(run_dirs: list[Path]) -> dict:
    """Compare rubric_breakdown across repeat runs (same sample ids)."""
    per_run: list[dict] = []
    for d in run_dirs:
        p = d / "turn_eval_runs.json"
        with open(p, encoding="utf-8") as f:
            rows = json.load(f)
        by_id: dict[str, dict] = {}
        for r in rows:
            rid = r["id"]
            raw_path = d / (r.get("raw_response_file") or "")
            raw_text = raw_path.read_text(encoding="utf-8") if raw_path.is_file() else ""
            raw_hash = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
            bd = None
            if r.get("parsed") and isinstance(r["parsed"], dict):
                bd = r["parsed"].get("rubric_breakdown")
            by_id[rid] = {
                "rubric_breakdown": bd,
                "ok": r.get("ok"),
                "raw_len": len(raw_text),
                "raw_sha256": raw_hash,
            }
        per_run.append({"out_dir": str(d), "by_id": by_id})

    all_ids = sorted(set(i for pr in per_run for i in pr["by_id"]))

    def _norm_bd(x):
        if x is None:
            return "__none__"
        return json.dumps(x, sort_keys=True, ensure_ascii=False)

    per_id: dict[str, dict] = {}
    for iid in all_ids:
        bds = [pr["by_id"].get(iid, {}).get("rubric_breakdown") for pr in per_run]
        hashes = [pr["by_id"].get(iid, {}).get("raw_sha256", "") for pr in per_run]
        per_id[str(iid)] = {
            "rubric_breakdown_all_equal": len({_norm_bd(x) for x in bds}) <= 1,
            "raw_all_equal": len(set(hashes)) <= 1,
            "rubric_breakdowns": bds,
            "raw_sha256": hashes,
        }

    return {
        "run_count": len(run_dirs),
        "run_dirs": [str(d) for d in run_dirs],
        "all_rubric_equal": all(per_id[k]["rubric_breakdown_all_equal"] for k in per_id),
        "all_raw_equal": all(per_id[k]["raw_all_equal"] for k in per_id),
        "per_sample_id": per_id,
    }


def write_rubric_only_report(
    batch_dir: Path, report: dict, seed: int, run_dirs: list[Path]
) -> None:
    id_to_intent: dict[str, str] = {}
    if run_dirs:
        with open(run_dirs[0] / "turn_eval_runs.json", encoding="utf-8") as f:
            for row in json.load(f):
                id_to_intent[str(row["id"])] = row.get("intent", "")

    per_id = report.get("per_sample_id", {})
    varied = sum(1 for k in per_id if not per_id[k].get("rubric_breakdown_all_equal", False))
    total = len(per_id)
    slim: dict[str, dict] = {}
    for sid, data in per_id.items():
        slim[sid] = {
            "intent": id_to_intent.get(sid, ""),
            "rubric_breakdowns": data.get("rubric_breakdowns"),
            "all_runs_identical": data.get("rubric_breakdown_all_equal", False),
        }

    out = {
        "note": "rubric_breakdown만 비교 (반복 실행 시 점수 변동성 확인용, LangGraph pipeline)",
        "sample_seed": seed,
        "run_count": report.get("run_count"),
        "run_dirs": report.get("run_dirs"),
        "summary": {
            "samples_total": total,
            "rubric_identical_across_all_runs": total - varied,
            "rubric_varied_across_runs": varied,
            "all_samples_identical": report.get("all_rubric_equal", False),
        },
        "by_sample_id": slim,
    }
    with open(batch_dir / "consistency_rubrics_only.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


# ── main ─────────────────────────────────────────────────────────────

def main() -> None:
    print("[langgraph-turn-eval] 시작 — 설정 로드 중...", flush=True)

    seed = int(os.getenv("TURN_EVAL_SAMPLE_SEED", "42"))
    sample_n = int(os.getenv("TURN_EVAL_SAMPLE_SIZE", "20"))
    meta_model = os.getenv("GEMINI_META_OPTIMIZER_MODEL", "gemini-2.5-pro")
    repeat = max(1, int(os.getenv("TURN_EVAL_REPEAT", "1")))
    skip_mad = _env_bool("TURN_EVAL_SKIP_MAD_CAMEL")
    mt_jsonl_raw = (os.getenv("TURN_EVAL_MT_JSONL") or "").strip()
    mt_sample_mode = (os.getenv("TURN_EVAL_MT_SAMPLE_MODE") or "random").strip()
    test_name_raw = (os.getenv("TURN_EVAL_TEST_NAME") or "").strip()
    max_concurrent = min(
        int(os.getenv("TURN_EVAL_MAX_CONCURRENT", "5")), 5
    )

    eval_model = os.getenv("GEMINI_MODEL", MODEL_NAME)

    if not mt_jsonl_raw:
        raise SystemExit(
            "LangGraph Turn_eval requires TURN_EVAL_MT_JSONL "
            "(multi-turn JSONL). Set the env var and retry."
        )

    mt_path = Path(mt_jsonl_raw)
    if not mt_path.is_file():
        raise SystemExit(f"TURN_EVAL_MT_JSONL not found: {mt_path.resolve()}")

    dataset_name = mt_path.stem
    dialogue_records = load_mt_jsonl(mt_path)

    try:
        sampled_dialogues = sample_mt_dialogue_records(
            dialogue_records, sample_n, seed, mode=mt_sample_mode
        )
    except ValueError as e:
        raise SystemExit(str(e)) from e

    tag_parts: list[str] = []
    if test_name_raw:
        tag_parts.append(test_name_raw)
    if dataset_name:
        tag_parts.append(dataset_name)
    run_tag = "_".join(
        _safe_tag_part(p, max_len=28)
        for p in tag_parts
        if _safe_tag_part(p, max_len=28)
    )

    batch_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    n_dialogues = len(sampled_dialogues)
    total_turns = sum(
        len(r.get("meta", {}).get("intent_gold") or [])
        for r in sampled_dialogues
    )
    print(
        f"[langgraph-turn-eval] 대화 {n_dialogues}개, 총 턴 {total_turns}개, "
        f"repeat={repeat}, concurrent={max_concurrent}, model={eval_model}",
        flush=True,
    )

    # Build graph once (reused across all tasks)
    graph = build_turn_eval_graph()

    # Build task list: (repeat × dialogue) combinations
    tasks: list[dict] = []
    task_meta: list[dict] = []  # parallel metadata for saving

    for r_idx in range(repeat):
        repeat_index = (r_idx + 1) if repeat > 1 else None
        out_dir = turn_eval_run_out_dir(
            batch_id, repeat_index=repeat_index, run_tag=run_tag
        )
        for rec in sampled_dialogues:
            task_input = dialogue_to_graph_input(
                rec,
                eval_model=eval_model,
                sleep_time=SLEEP_TIME,
                repeat_index=repeat_index,
                batch_id=batch_id,
                run_tag=run_tag,
            )
            tasks.append(task_input)
            task_meta.append({
                "out_dir": out_dir,
                "repeat_index": repeat_index,
            })

    # Run all tasks concurrently
    results = run_batch_sync(tasks, graph, max_concurrent=max_concurrent)

    # Group results by repeat-run output dir and save
    from collections import defaultdict
    grouped: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
    for result, meta in zip(results, task_meta):
        grouped[str(meta["out_dir"])].append((result, meta))

    run_dirs: list[Path] = []
    run_meta_extra = {
        "mt_jsonl": str(mt_path.resolve()),
        "mt_dialogues_sampled": n_dialogues,
        "mt_sample_mode": mt_sample_mode,
    }

    for out_dir_str in sorted(grouped.keys()):
        out_dir = Path(out_dir_str)
        items = grouped[out_dir_str]
        repeat_index = items[0][1]["repeat_index"]

        # Merge completed_turns from all conversations in this repeat
        all_completed: list[dict] = []
        for result, _ in items:
            all_completed.extend(result.get("completed_turns") or [])

        # Build a merged state for saving
        merged_state: dict = {
            "completed_turns": all_completed,
            "eval_result": _build_merged_structural_summary(all_completed),
        }

        save_run_results(
            out_dir,
            merged_state,
            batch_id=batch_id,
            seed=seed,
            eval_model=eval_model,
            meta_model=meta_model,
            skip_mad_camel=skip_mad,
            run_meta_extra={
                **run_meta_extra,
                "repeat_index": repeat_index,
                "pipeline": "langgraph",
            },
        )
        run_dirs.append(out_dir)

    # Consistency report for repeat runs
    if repeat > 1 and len(run_dirs) > 1:
        batch_dir = turn_eval_batch_out_dir(batch_id, run_tag=run_tag)
        batch_dir.mkdir(parents=True, exist_ok=True)
        report = build_consistency_report(run_dirs)
        report["sample_seed"] = seed
        report["sample_size"] = total_turns
        report["skip_mad_camel"] = skip_mad
        with open(batch_dir / "consistency_report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        write_rubric_only_report(batch_dir, report, seed, run_dirs)
        with open(batch_dir / "batch_meta.json", "w", encoding="utf-8") as f:
            json.dump(
                {
                    "batch_id": batch_id,
                    "repeat": repeat,
                    "pipeline": "langgraph",
                    "run_dirs": [str(d) for d in run_dirs],
                    "consistency_report": str(batch_dir / "consistency_report.json"),
                    "consistency_rubrics_only": str(batch_dir / "consistency_rubrics_only.json"),
                },
                f, ensure_ascii=False, indent=2,
            )
        print(f"\nRepeat batch summary: {batch_dir}/")
        print(f"  all_rubric_equal={report['all_rubric_equal']}, all_raw_equal={report['all_raw_equal']}")

    print("\n[langgraph-turn-eval] 완료.", flush=True)


def _build_merged_structural_summary(runs: list[dict]) -> dict:
    """Build structural summary from merged completed_turns (all conversations)."""
    from code.utils.turn_eval_validator import INTENT_TO_RUBRICS
    from run_turn_eval_mad_optimizer import apply_gold_aggregates_to_summary

    ok_count = sum(1 for r in runs if r.get("ok"))
    with_gold = [r for r in runs if r.get("intent_match") is not None]
    correct_intent = sum(1 for r in with_gold if r.get("intent_match") is True)

    merged: dict = {
        "total": len(runs),
        "structural_pass": ok_count,
        "structural_fail": len(runs) - ok_count,
        "intent_to_allowed_rubrics": {
            k: sorted(v) for k, v in sorted(INTENT_TO_RUBRICS.items())
        },
        "joint_intent_mode": True,
        "pipeline": "langgraph",
        "intent_gold_match": {
            "count_with_gold": len(with_gold),
            "correct": correct_intent,
            "wrong": len(with_gold) - correct_intent,
            "mismatches": [
                {"id": r["id"], "gold": r["intent"], "predicted": r.get("predicted_intent")}
                for r in with_gold
                if r.get("intent_match") is False
            ],
        },
        "failures": [
            {
                "id": r["id"],
                "intent": r["intent"],
                "validation_error": r.get("validation_error"),
                "parse_error": r.get("parse_error"),
            }
            for r in runs
            if not r.get("ok")
        ],
    }
    apply_gold_aggregates_to_summary(runs, merged)
    return merged


if __name__ == "__main__":
    main()
