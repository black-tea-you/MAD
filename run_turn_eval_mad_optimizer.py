"""
N4 Turn_eval: sample 20 from numbered intent dataset, run rubric evaluator,
structural validation, MAD debate on consistency, then CAMEL meta-optimizer (Gemini 2.5 Pro default).

Env:
  GEMINI_MODEL              — Turn_eval + debate players (via run_baseline)
  GEMINI_META_OPTIMIZER_MODEL — Meta optimizer (default: gemini-2.5-pro)
  TURN_EVAL_SAMPLE_SEED     — int, default 42
  TURN_EVAL_SAMPLE_SIZE     — int, default 20
  TURN_EVAL_REPEAT          — run full pipeline this many times (same seed → same sample), default 1
  TURN_EVAL_SKIP_MAD_CAMEL  — if 1/true: only Turn_eval + save (no debate/CAMEL); good for repeat consistency checks
  TURN_EVAL_PREVIOUS_SUMMARY — optional text for ##previous_turns_summary## in turn_eval_prompt (default: "(제공 없음)")
  TURN_EVAL_MT_JSONL       — if set, read multi-turn JSONL (e.g. NEW_MT_BENCH); TURN_EVAL_SAMPLE_SIZE = number of dialogues to sample; each human turn in meta.intent_gold becomes one eval row with prior-turn summary filled in.
                             Optional per intent_gold entry: rubric_breakdown_gold — { "R1": 4, "R2": 3, ... } (1–5 ints). When present, MAD/CAMEL digest and cards include target vs model rubric scores. Same key on rows in all_intents_numbered.json also works.
                             meta.tier_gold (parallel to intent_gold, same `turn`): per-turn tier high|mid|low. Used with docs/TURN_EVAL_SCORE_TIER_BANDS.md to flag rubric score vs tier alignment and score distributions for MAD/CAMEL.
  TURN_EVAL_MT_SAMPLE_MODE — only with TURN_EVAL_MT_JSONL: `random` (default) = sample TURN_EVAL_SAMPLE_SIZE dialogues with seed; `sequential` = first N lines of the file in order (N = min(sample_size, len(file))). When sample_size >= dialogue count, full file is used in file order (same as random).
  TURN_EVAL_MT_MSG_MAX_CHARS — max chars per prior message when building context (default 2000)
  TURN_EVAL_TEST_NAME       — optional run label for output dir names (e.g. qwen_intent_a1)
  COLAB_OLLAMA_NUM_CTX / OLLAMA_NUM_CTX — LLM_PROVIDER=colab(Ollama)일 때만: 요청마다 `options.num_ctx` 로 컨텍스트 창(토큰). 긴 turn_eval_prompt + MT 요약이 기본 4096을 넘기면 빈 응답·파싱 실패가 나기 쉬움 → Colab에서는 보통 16384~32768 권장.
  TURN_EVAL_PROMPT_VARIANT — `legacy` (default): gold intent in prompt (##intent##), full rubrics. `joint`: blind intent + rubrics in one JSON vs gold. `intent_only`: **짧은 프롬프트**로 blind 의도만 (`predicted_intent`+`intent_cot`); 골드 의도와 일치율은 `structural_summary.intent_gold_match` / `turn_eval_runs.json`의 `intent_match`.
  TURN_EVAL_SYSTEM_PROMPT_FILE — if set, UTF-8 file path used as turn_eval template instead of `config4all.json` (`turn_eval_prompt` / `turn_eval_joint_prompt`). Still use `TURN_EVAL_PROMPT_VARIANT=joint` when the file is the joint template.
  TURN_EVAL_RESUME_FROM — directory with turn_eval_runs.json + structural_summary.json (e.g. Optimized/YYYY-MM-DD/te_HHMMSS or legacy Optimized/N4_turn_eval_*); runs **MAD + CAMEL only** in place. Uses optimized_prompt.json `original_prompt` when present.

Prereq: run `python data/dataset_conversation/merge_intent_datasets.py` and
        `python code/utils/sync_turn_eval_to_config.py` once to refresh artifacts.
        (MT mode skips the merged JSON requirement.)

Outputs: Optimized/YYYY-MM-DD/te_HHMMSS/ (te = turn eval). Repeat runs use te_HHMMSS_rN;
        batch summary: te_batch_HHMMSS under the same date folder. Legacy flat N4_turn_eval_* dirs are still valid for TURN_EVAL_RESUME_FROM.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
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

print(
    "[turn_eval] 무거운 모듈 import 중 (run_baseline 등 — Colab에서 수십 초 걸릴 수 있음)...",
    flush=True,
)
from run_baseline import Debate, MODEL_NAME, TEMPERATURE, SLEEP_TIME

print("[turn_eval] run_baseline 로드 완료 — 나머지 유틸 import...", flush=True)
from code.utils.agent import Agent
from code.utils.prompt_optimizer import TurnEvalPromptOptimizerAgent
from code.utils.turn_eval_validator import (
    INTENT_TO_RUBRICS,
    validate_turn_eval_intent_only_output,
    validate_turn_eval_joint_output,
    validate_turn_eval_output,
)

NODE_NAME = "N4_turn_eval"
OPTIMIZED_ROOT = Path("Optimized")
# Short run folder name under Optimized/<date>/ (replaces long N4_turn_eval_<stamp>)
TURN_EVAL_RUN_DIR_PREFIX = "te"
MERGED_JSON = Path("data/dataset_conversation/all_intents_numbered.json")
CONFIG_PATH = Path("code/utils/config4all.json")


def _safe_tag_part(s: str, *, max_len: int = 40) -> str:
    """Normalize text for use in output directory names."""
    t = re.sub(r"[^A-Za-z0-9._-]+", "_", (s or "").strip())
    t = t.strip("._-")
    if not t:
        return ""
    return t[:max_len]


def turn_eval_run_out_dir(
    batch_id: str,
    *,
    repeat_index: int | None = None,
    run_tag: str = "",
) -> Path:
    """
    batch_id format: YYYYMMDD_HHMMSS
    -> Optimized/YYYY-MM-DD/te_HHMMSS(_<tag>)  or  .../te_HHMMSS(_<tag>)_rN when repeat_index is set.
    """
    if "_" not in batch_id or len(batch_id) < 15:
        raise ValueError(f"batch_id must be YYYYMMDD_HHMMSS, got {batch_id!r}")
    date_part, time_part = batch_id.split("_", 1)
    if len(date_part) != 8 or not time_part.isdigit() or len(time_part) != 6:
        raise ValueError(f"batch_id must be YYYYMMDD_HHMMSS, got {batch_id!r}")
    y, m, d = date_part[:4], date_part[4:6], date_part[6:8]
    date_dir = f"{y}-{m}-{d}"
    tag = _safe_tag_part(run_tag)
    tag_mid = f"_{tag}" if tag else ""
    suffix = f"_r{repeat_index}" if repeat_index is not None else ""
    return OPTIMIZED_ROOT / date_dir / f"{TURN_EVAL_RUN_DIR_PREFIX}_{time_part}{tag_mid}{suffix}"


def turn_eval_batch_out_dir(batch_id: str, *, run_tag: str = "") -> Path:
    """Repeat-batch summary: Optimized/YYYY-MM-DD/te_batch_HHMMSS(_<tag>)"""
    if "_" not in batch_id or len(batch_id) < 15:
        raise ValueError(f"batch_id must be YYYYMMDD_HHMMSS, got {batch_id!r}")
    date_part, time_part = batch_id.split("_", 1)
    y, m, d = date_part[:4], date_part[4:6], date_part[6:8]
    date_dir = f"{y}-{m}-{d}"
    tag = _safe_tag_part(run_tag)
    tag_mid = f"_{tag}" if tag else ""
    return OPTIMIZED_ROOT / date_dir / f"{TURN_EVAL_RUN_DIR_PREFIX}_batch_{time_part}{tag_mid}"

MODERATOR_PROMPT_TURN_EVAL = """Now the ##round## round of debate for both sides has ended.

Affirmative side arguing:
##aff_ans##

Negative side arguing:
##neg_ans##

You are the moderator. The topic is whether Turn_eval rubric judgments (for coding-assistant user prompts) are consistent and defensible under the system prompt and intent-to-rubric rules, and whether structural validation failures indicate prompt weakness.
When the debate topic or digest mentions **dataset quality tiers (high / mid / low)** paired with rubric scores, you must also weigh **tier calibration**: e.g. do low-tier prompts get too many mid/high scores (over-scoring), or high-tier prompts too many low scores? Reference the score→tier bands explained in the topic (same idea as docs/TURN_EVAL_SCORE_TIER_BANDS.md).

Output strictly valid JSON with this shape (no markdown):
{"Whether there is a preference": "Yes" or "No", "Supported Side": "Affirmative" or "Negative" or "", "Reason": "up to 4 sentences", "debate_answer": ""}

If one side clearly wins, set "Whether there is a preference" to "Yes", set Supported Side, explain in Reason, and put exactly one token in debate_answer: AFFIRMATIVE, NEGATIVE, or TIE.

If there is no clear winner yet, set "Whether there is a preference" to "No", leave debate_answer as "".
"""

JUDGE_PROMPT_LAST2_TURN_EVAL = """Therefore, regarding the topic: ##debate_topic##
You MUST make a final decision now. Pick the more logically sound side about Turn_eval quality.
If the topic covered dataset tiers (high/mid/low) versus rubric score distributions, factor that calibration debate into your judgment.
Output strictly valid JSON: {"Reason": "one or two sentences", "debate_answer": "AFFIRMATIVE" or "NEGATIVE" or "TIE"}.
The debate_answer must be exactly one of those three tokens."""


class TurnEvalRunner(Agent):
    def evaluate(self, template: str, intent: str, text: str, previous_summary: str | None = None) -> str:
        prev = (
            previous_summary
            if previous_summary is not None
            else os.getenv("TURN_EVAL_PREVIOUS_SUMMARY", "")
        ).strip() or "(제공 없음)"
        user_content = (
            template.replace("##intent##", intent)
            .replace("##text##", text)
            .replace("##previous_turns_summary##", prev)
        )
        self.memory_lst = [{"role": "user", "content": user_content}]
        return self.ask()


def parse_optimizer_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except Exception:
        pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > -1 and end > start:
        try:
            return json.loads(cleaned[start : end + 1])
        except Exception:
            pass
    return {"reasoning": "parsing failed", "optimized_system_prompt": text}


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def sample_rows(rows: list[dict], k: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    if k >= len(rows):
        return list(rows)
    return rng.sample(rows, k)


def sample_mt_dialogue_records(rows: list[dict], k: int, seed: int, *, mode: str) -> list[dict]:
    """
    MT JSONL: each row is one multi-turn dialogue.
    - random (default): same as sample_rows (seeded shuffle subset when k < len).
    - sequential: first min(k, len(rows)) records in file order.
    """
    m = (mode or "random").strip().lower()
    if m not in ("random", "sequential"):
        raise ValueError(f"TURN_EVAL_MT_SAMPLE_MODE must be 'random' or 'sequential', got {mode!r}")
    if k >= len(rows):
        return list(rows)
    if m == "sequential":
        return list(rows[:k])
    return random.Random(seed).sample(rows, k)


_RUBRIC_KEY_RE = re.compile(r"^R[1-4]$", re.IGNORECASE)


def _normalize_rubric_dict(d: object) -> dict[str, int] | None:
    """Keep only R1–R4 with integer scores in 1..5; keys normalized to R1..R4."""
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


def _pred_rubric_breakdown(run: dict) -> dict[str, int]:
    p = run.get("parsed")
    if not isinstance(p, dict):
        return {}
    bd = p.get("rubric_breakdown")
    if not isinstance(bd, dict):
        return {}
    norm = _normalize_rubric_dict(bd)
    return norm or {}


def _format_rubric_target_vs_actual(gold: dict[str, int], pred: dict[str, int]) -> str:
    parts: list[str] = []
    for rk in sorted(gold.keys()):
        gv = gold[rk]
        if rk not in pred:
            parts.append(f"{rk} target={gv} actual=(없음)")
        elif pred[rk] == gv:
            parts.append(f"{rk} target={gv} actual={gv}")
        else:
            parts.append(f"{rk} target={gv} actual={pred[rk]} (Δ{pred[rk] - gv:+d})")
    return " | ".join(parts)


_VALID_TIER_GOLD = frozenset({"high", "mid", "low"})

_SCORE_TO_ALLOWED_TIERS: dict[int, frozenset[str]] = {
    5: frozenset({"high"}),
    4: frozenset({"high", "mid"}),
    3: frozenset({"mid"}),
    2: frozenset({"mid", "low"}),
    1: frozenset({"low"}),
}


def _normalize_tier_gold(v: object) -> str | None:
    if v is None:
        return None
    s = str(v).strip().lower()
    if s == "medium":
        s = "mid"
    return s if s in _VALID_TIER_GOLD else None


def _tier_allows_score(tier: str, score: int) -> bool:
    allowed = _SCORE_TO_ALLOWED_TIERS.get(score)
    if allowed is None:
        return False
    return tier in allowed


def _tier_score_alignment_aggregate(runs: list[dict]) -> dict:
    """
    Per docs/TURN_EVAL_SCORE_TIER_BANDS.md: each rubric cell (structural pass only)
    is aligned if dataset tier_gold ∈ T(score).
    """
    with_tier = [r for r in runs if _normalize_tier_gold(r.get("tier_gold"))]
    mis: list[dict] = []
    cells_total = 0
    cells_aligned = 0
    hist: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for r in with_tier:
        tier = _normalize_tier_gold(r.get("tier_gold")) or ""
        if not r.get("ok"):
            continue
        pred = _pred_rubric_breakdown(r)
        for rk, sv in sorted(pred.items()):
            cells_total += 1
            hist[tier][str(sv)] += 1
            if _tier_allows_score(tier, sv):
                cells_aligned += 1
            else:
                allowed = sorted(_SCORE_TO_ALLOWED_TIERS.get(sv, frozenset()))
                mis.append(
                    {
                        "id": r["id"],
                        "tier_gold": tier,
                        "rubric": rk,
                        "score": sv,
                        "allowed_tiers_for_score": allowed,
                    }
                )

    dist_out: dict[str, dict[str, int]] = {}
    for tier, d in hist.items():
        dist_out[tier] = {k: d[k] for k in sorted(d.keys(), key=int)}

    return {
        "runs_with_tier_gold": len(with_tier),
        "reference": "docs/TURN_EVAL_SCORE_TIER_BANDS.md",
        "rubric_cells_compared": cells_total,
        "rubric_cells_tier_aligned": cells_aligned,
        "rubric_cells_tier_misaligned": cells_total - cells_aligned,
        "score_histogram_by_tier": dist_out,
        "misalignments": mis[:80],
    }


def _rubric_gold_aggregate(runs: list[dict]) -> dict:
    """Stats for structural_summary when rubric_breakdown_gold is present on runs."""
    with_gold = [
        r
        for r in runs
        if isinstance(r.get("rubric_breakdown_gold"), dict) and r["rubric_breakdown_gold"]
    ]
    mismatches: list[dict] = []
    exact_turns = 0
    for r in with_gold:
        gold = r["rubric_breakdown_gold"]
        pred = _pred_rubric_breakdown(r)
        turn_ok = all(pred.get(k) == gold[k] for k in gold)
        if turn_ok:
            exact_turns += 1
        for rk in sorted(gold.keys()):
            gv = gold[rk]
            pv = pred.get(rk)
            if pv != gv:
                mismatches.append(
                    {"id": r["id"], "rubric": rk, "target": gv, "actual": pv}
                )
    return {
        "turns_with_rubric_gold": len(with_gold),
        "turns_rubric_all_match_gold": exact_turns,
        "rubric_mismatches": mismatches,
    }


def apply_gold_aggregates_to_summary(runs: list[dict], structural_summary: dict) -> None:
    """Attach rubric/tier gold rollups to structural_summary (mutates in place)."""
    rag = _rubric_gold_aggregate(runs)
    if rag.get("turns_with_rubric_gold", 0):
        structural_summary["rubric_gold_vs_model"] = rag
    else:
        structural_summary.pop("rubric_gold_vs_model", None)

    tag = _tier_score_alignment_aggregate(runs)
    if tag.get("runs_with_tier_gold", 0):
        structural_summary["tier_score_alignment"] = tag
    else:
        structural_summary.pop("tier_score_alignment", None)


def _truncate_msg(s: str, max_len: int) -> str:
    s = (s or "").strip()
    if len(s) <= max_len:
        return s
    return s[: max(0, max_len - 24)] + "\n...(truncated)..."


def build_previous_turns_summary_from_conv(
    conversations: list[dict], human_index: int, *, max_chars_per_msg: int
) -> str:
    """Summarize dialogue turns strictly before the human message at `human_index`."""
    lines: list[str] = []
    for i in range(human_index):
        if i >= len(conversations):
            break
        turn = conversations[i]
        role = "사용자" if turn.get("from") == "human" else "어시스턴트"
        body = _truncate_msg(turn.get("value") or "", max_chars_per_msg)
        lines.append(f"[턴 {i + 1}] {role}:\n{body}")
    return "\n\n".join(lines) if lines else "(제공 없음)"


def load_mt_jsonl(path: Path) -> list[dict]:
    out: list[dict] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            out.append(json.loads(line))
    return out


def expand_mt_records_to_eval_rows(records: list[dict], *, max_chars_per_msg: int) -> list[dict]:
    """One row per (dialogue × intent_gold human turn)."""
    rows: list[dict] = []
    for rec in records:
        conv = rec.get("conversations") or []
        meta = rec.get("meta") or {}
        seed_id = meta.get("seed_id", "unknown")
        tier_by_turn: dict[int, str] = {}
        for tg in meta.get("tier_gold") or []:
            tn = tg.get("turn")
            if tn is None:
                continue
            tv = _normalize_tier_gold(tg.get("tier"))
            if tv:
                tier_by_turn[int(tn)] = tv
        for ig in meta.get("intent_gold") or []:
            turn_n = ig.get("turn")
            intent = (ig.get("intent") or "").strip().upper()
            human_index = ig.get("human_index")
            if human_index is None or human_index < 0 or human_index >= len(conv):
                continue
            human_msg = conv[human_index]
            if human_msg.get("from") != "human":
                continue
            text = human_msg.get("value") or ""
            prev = build_previous_turns_summary_from_conv(conv, human_index, max_chars_per_msg=max_chars_per_msg)
            tid = f"{seed_id}#t{turn_n}"
            row_d: dict = {
                "id": tid,
                "intent": intent,
                "text": text,
                "source": f"mt_jsonl:{seed_id}",
                "previous_turns_summary": prev,
            }
            rg = _normalize_rubric_dict(ig.get("rubric_breakdown_gold") or ig.get("rubric_gold"))
            if rg:
                row_d["rubric_breakdown_gold"] = rg
            if turn_n is not None and int(turn_n) in tier_by_turn:
                row_d["tier_gold"] = tier_by_turn[int(turn_n)]
            rows.append(row_d)
    return rows


def build_summary_cards(runs: list[dict]) -> list[str]:
    cards = []
    for r in runs:
        bd = None
        if r.get("parsed") and isinstance(r["parsed"], dict):
            bd = r["parsed"].get("rubric_breakdown")
        snippet = (r.get("text") or "")[:140].replace("\n", " ")
        pred = r.get("predicted_intent")
        im = r.get("intent_match")
        extra = ""
        if pred is not None:
            extra = f" pred={pred!r} intent_match={im!r}"
        gold_r = _normalize_rubric_dict(r.get("rubric_breakdown_gold"))
        vs_line = ""
        if gold_r:
            vs_line = " rubric_target_vs_actual=" + _format_rubric_target_vs_actual(gold_r, _pred_rubric_breakdown(r))
        tg = _normalize_tier_gold(r.get("tier_gold"))
        tier_line = ""
        if tg:
            tier_line = f" tier_gold={tg}"
            if r.get("ok"):
                pr = _pred_rubric_breakdown(r)
                if pr:
                    na = sum(1 for sv in pr.values() if _tier_allows_score(tg, sv))
                    tier_line += f" tier_cells_aligned={na}/{len(pr)}"
        cards.append(
            f"[id={r['id']}] gold_intent={r.get('intent')} struct_ok={r['ok']}{extra} "
            f"err={r.get('validation_error')!r} text={snippet!r} breakdown={bd!r}{vs_line}{tier_line}"
        )
    return cards


def build_turn_eval_digest_for_llm(
    runs: list[dict],
    *,
    joint_intent_mode: bool = False,
    intent_only_mode: bool = False,
) -> str:
    """
    MAD/CAMEL이 토큰 효율적으로 읽을 수 있도록, 턴별 루브릭 점수·의도 불일치를 서술형으로 정리한다.
    (표 형식이 아닌 불릿·짧은 줄 나열.)
    """
    lines: list[str] = []
    n = len(runs)
    ok_n = sum(1 for r in runs if r.get("ok"))
    lines.append("## Turn_eval 요약 (토론·메타최적화용)")
    lines.append("")
    lines.append(
        f"- 평가한 사용자 턴 수: {n}개. 구조 검증(JSON 키·1~5 정수) 통과 {ok_n}건, 실패 {n - ok_n}건."
    )
    n_tier = sum(1 for r in runs if _normalize_tier_gold(r.get("tier_gold")))
    n_rubric_g = sum(
        1
        for r in runs
        if _normalize_rubric_dict(r.get("rubric_breakdown_gold"))
    )
    lines.append(
        f"- **골드 메타(데이터셋)**: `tier_gold`가 붙은 턴 **{n_tier}/{n}**, "
        f"`rubric_breakdown_gold`가 붙은 턴 **{n_rubric_g}/{n}**."
    )
    if n_tier and not n_rubric_g:
        lines.append(
            "  - (티어만 있고 루브릭 정답 점수가 없으면 아래 **루브릭 정답(target) vs 모델** 절은 생략되고, **티어 vs 점수 정합** 위주로 읽으면 됩니다.)"
        )
    lines.append("")

    if joint_intent_mode or intent_only_mode:
        with_gold = [r for r in runs if r.get("intent_match") is not None]
        correct = sum(1 for r in with_gold if r.get("intent_match") is True)
        wrong = [r for r in with_gold if r.get("intent_match") is False]
        _mode = "intent-only (루브릭 없음)" if intent_only_mode and not joint_intent_mode else "Joint 의도+루브릭"
        lines.append(
            f"- {_mode}: 골드와 predicted_intent가 같은 경우 {correct}/{len(with_gold)}건, 다른 경우 {len(wrong)}건."
        )
        lines.append("")
        if wrong:
            lines.append("### 의도 불일치 (골드 라벨 ≠ predicted_intent)")
            lines.append(
                "토론 시 이 항목들을 근거로 프롬프트의 의도 정의·구분(특히 SETTING vs CREATION)이 충분한지 논의하십시오."
            )
            for r in wrong:
                snippet = (r.get("text") or "")[:220].replace("\n", " ")
                lines.append(
                    f"- **{r['id']}**: 골드 `{r.get('intent')}` → 모델 예측 `{r.get('predicted_intent')}` | "
                    f"발화 앞부분: {snippet!r}"
                )
            lines.append("")

    rubric_agg = _rubric_gold_aggregate(runs)
    n_rg = rubric_agg["turns_with_rubric_gold"]
    if n_rg:
        exact = rubric_agg["turns_rubric_all_match_gold"]
        lines.append("### 루브릭 정답(target) vs 모델 실제 점수")
        lines.append(
            f"- 정답 루브릭이 제공된 턴: {n_rg}/{n}개. "
            f"해당 턴 중 정답과 모델 점수가 전부 같은 턴: {exact}/{n_rg}개."
        )
        mm = rubric_agg["rubric_mismatches"]
        if mm:
            lines.append("- **불일치 목록** (각 줄: 턴 id, 루브릭, 정답→실제):")
            for item in mm:
                act = item["actual"]
                act_s = "(키 없음)" if act is None else str(act)
                lines.append(
                    f"  - `{item['id']}` / {item['rubric']}: target={item['target']}, actual={act_s}"
                )
        else:
            lines.append("- 제공된 정답 루브릭과 모델 출력이 모두 일치합니다.")
        lines.append("")

    t_agg = _tier_score_alignment_aggregate(runs)
    if t_agg["runs_with_tier_gold"]:
        lines.append("### 데이터셋 품질 티어(high / mid / low) vs 모델 루브릭 점수")
        lines.append(
            "- **정합 규칙** (`docs/TURN_EVAL_SCORE_TIER_BANDS.md`와 동일): "
            "점수 5→허용 티어 {high}, 4→{high,mid}, 3→{mid}, 2→{mid,low}, 1→{low}. "
            "해당 턴의 골드 티어가 그 점수의 허용 집합에 포함되면 정합(aligned), 아니면 불일치."
        )
        lines.append(
            f"- 구조 검증 통과 턴에서 비교한 루브릭 **칸** 수: {t_agg['rubric_cells_compared']}개, "
            f"그중 티어와 정합: {t_agg['rubric_cells_tier_aligned']}개, 불일치: {t_agg['rubric_cells_tier_misaligned']}개."
        )
        if not t_agg["rubric_cells_compared"]:
            lines.append("- (비교 가능한 칸 없음: 전부 구조 실패이거나 rubric_breakdown 비어 있음.)")
        hist = t_agg.get("score_histogram_by_tier") or {}
        if hist:
            lines.append("- **티어별 모델 점수 분포**(해당 턴의 rubric_breakdown에 등장한 1~5 횟수; 토론에서 과채점·분포 왜곡을 논의하십시오):")
            for tier in sorted(hist.keys()):
                parts = [f"{s}점×{hist[tier][s]}" for s in sorted(hist[tier].keys(), key=int)]
                lines.append(f"  - **{tier}**: " + ", ".join(parts))
            lines.append("")
        mm_t = t_agg.get("misalignments") or []
        if mm_t:
            lines.append("- **티어 불일치 예시**(골드 티어가 해당 점수의 허용 티어에 없음):")
            for item in mm_t[:25]:
                lines.append(
                    f"  - `{item['id']}` tier={item['tier_gold']} {item['rubric']}={item['score']} "
                    f"(이 점수 허용 티어: {', '.join(item['allowed_tiers_for_score'])})"
                )
            lines.append("")
        lines.append(
            "**MAD 지시:** Affirmative/Negative는 반드시 **점수 분포가 데이터 티어와 어떻게 어긋나는지**(예: low 대화에 3–5가 많은지)와, "
            "그것이 **시스템 프롬프트·앵커의 문제인지 데이터 라벨의 문제인지**를 주장으로 다룰 것."
        )
        lines.append("")

    if intent_only_mode and not joint_intent_mode:
        lines.append("### 턴별 의도 (intent-only, 루브릭 없음)")
        for r in runs:
            pred = r.get("predicted_intent")
            im = r.get("intent_match")
            if im is True:
                match_s = "의도_일치"
            elif im is False:
                match_s = "의도_불일치"
            else:
                match_s = "의도비교_해당없음"
            snippet = (r.get("text") or "")[:180].replace("\n", " ")
            err = r.get("validation_error") or r.get("parse_error") or ""
            lines.append(
                f"- **{r['id']}** | 골드=`{r.get('intent')}` | predicted=`{pred}` | {match_s} | struct_ok={r.get('ok')}"
                + (f" | err={err!r}" if err else "")
            )
            lines.append(f"  - 발화 앞부분: {snippet!r}")
            lines.append("")
    else:
        lines.append("### 턴별 루브릭 점수 (모델이 선택한 의도에 맞게 채점된 rubric_breakdown, 1~5)")
        lines.append("각 줄은 한 사용자 턴이다. 점수는 해당 턴의 predicted_intent에 허용된 R만 포함한다.")
        for r in runs:
            parsed = r.get("parsed") if isinstance(r.get("parsed"), dict) else {}
            bd = parsed.get("rubric_breakdown") if isinstance(parsed, dict) else None
            bd = bd if isinstance(bd, dict) else {}
            ordered = sorted(bd.keys(), key=lambda x: (len(x), x))
            score_line = ", ".join(f"{k}={bd[k]}" for k in ordered) if ordered else "(채점 없음)"
            pred = r.get("predicted_intent")
            im = r.get("intent_match")
            if im is True:
                match_s = "의도_일치"
            elif im is False:
                match_s = "의도_불일치"
            else:
                match_s = "의도비교_해당없음(legacy)"
            snippet = (r.get("text") or "")[:180].replace("\n", " ")
            lines.append(f"- **{r['id']}** | 골드_intent=`{r.get('intent')}` | predicted=`{pred}` | {match_s} | struct_ok={r.get('ok')}")
            lines.append(f"  - rubric_breakdown: {score_line}")
            gold_r = _normalize_rubric_dict(r.get("rubric_breakdown_gold"))
            if gold_r:
                pr = _pred_rubric_breakdown(r)
                lines.append(f"  - rubric_target_vs_actual: {_format_rubric_target_vs_actual(gold_r, pr)}")
            tg = _normalize_tier_gold(r.get("tier_gold"))
            if tg:
                if r.get("ok"):
                    pr2 = _pred_rubric_breakdown(r)
                    if pr2:
                        cells = []
                        for rk, sv in sorted(pr2.items()):
                            ok_t = _tier_allows_score(tg, sv)
                            cells.append(f"{rk}={sv}({'티어정합' if ok_t else '티어불일치'})")
                        lines.append(f"  - dataset_tier_gold={tg} | " + ", ".join(cells))
                    else:
                        lines.append(f"  - dataset_tier_gold={tg} | (rubric 없음)")
                else:
                    lines.append(f"  - dataset_tier_gold={tg} | struct 실패로 티어·점수 정합 생략")
            lines.append(f"  - 사용자 발화 앞부분: {snippet!r}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_debate_topic(prompt_excerpt: str, cards: list[str], digest: str = "") -> str:
    n = len(cards)
    body = (
        "[Target Node: N4 Turn_eval]\n\n"
        f"{n} user turns were scored by a Turn_eval model using intent-specific rubrics R1–R4. "
        "Structural checks required exact rubric key sets per intent and integer scores 1–5.\n\n"
        "When the digest reports **dataset tier gold** (high / mid / low) per turn, you MUST extend the debate to "
        "**tier–score calibration**: given the fixed mapping from rubric scores to allowed tiers "
        "(5→high only; 4→high,mid; 3→mid only; 2→mid,low; 1→low only), discuss whether the **empirical distribution** "
        "of model scores per tier matches expectations (e.g. many 3–5 on low-tier prompts ⇒ possible over-scoring). "
        "Both sides should argue whether the Turn_eval prompt, rubric anchors, or labels need change.\n\n"
        "Affirmative: The Turn_eval system prompt is adequate; scores are generally defensible.\n"
        "Negative: The prompt is ambiguous or inconsistent; failures and odd scores show needed edits.\n\n"
        "--- Turn_eval prompt (first 1200 chars) ---\n"
        f"{prompt_excerpt[:1200]}\n\n"
        "--- Per-sample cards (compact) ---\n"
        + "\n".join(cards)
    )
    if digest.strip():
        body += "\n\n--- Structured digest for analysis (read carefully; Korean) ---\n" + digest.strip() + "\n"
    return body


def _safe_filename_part(s: str) -> str:
    """Windows-safe: drop # : * ? etc. from path segments."""
    t = re.sub(r"[^\w.\-]+", "_", (s or "").strip())
    return (t[:96] or "x").strip("._") or "x"


def save_turn_eval_raws(out_dir: Path, runs: list[dict]) -> None:
    raw_dir = out_dir / "turn_eval_runs_raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for r in runs:
        sid = _safe_filename_part(str(r.get("id", "x")))
        fname = f"id_{sid}_{_safe_filename_part(str(r.get('intent', '')))}.txt"
        rel = f"turn_eval_runs_raw/{fname}"
        (raw_dir / fname).write_text(r.get("_raw_response") or "", encoding="utf-8", newline="\n")
        r["raw_response_file"] = rel


def save_debate_transcript_plaintext(out_dir: Path, transcript: list[dict]) -> None:
    lines: list[str] = []
    for entry in transcript:
        role = entry.get("role", "?")
        rnd = entry.get("round", "?")
        lines.append("=" * 80)
        lines.append(f"round={rnd!s}  role={role}")
        lines.append("=" * 80)
        lines.append(entry.get("content") or "")
        lines.append("")
    (out_dir / "debate_transcript.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def debate_config_turn_eval(base: dict, topic: str) -> dict:
    cfg = base.copy()
    cfg["debate_topic"] = topic
    cfg["base_answer"] = ""
    cfg["debate_answer"] = ""
    cfg["moderator_prompt"] = MODERATOR_PROMPT_TURN_EVAL
    cfg["judge_prompt_last2"] = JUDGE_PROMPT_LAST2_TURN_EVAL
    return cfg


def _env_bool(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def build_consistency_report(run_dirs: list[Path]) -> dict:
    """Compare rubric_breakdown and raw responses across runs (same sample ids)."""
    per_run: list[dict] = []
    for d in run_dirs:
        p = d / "turn_eval_runs.json"
        with open(p, encoding="utf-8") as f:
            rows = json.load(f)
        by_id: dict[int, dict] = {}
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
        dr = d / "debate_result.json"
        debate = {}
        if dr.is_file():
            with open(dr, encoding="utf-8") as f:
                debate = json.load(f)
        per_run.append({"out_dir": str(d), "by_id": by_id, "debate_answer": debate.get("debate_answer", "")})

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

    debate_answers = [pr.get("debate_answer", "") for pr in per_run]
    return {
        "run_count": len(run_dirs),
        "run_dirs": [str(d) for d in run_dirs],
        "all_rubric_equal": all(per_id[k]["rubric_breakdown_all_equal"] for k in per_id),
        "all_raw_equal": all(per_id[k]["raw_all_equal"] for k in per_id),
        "debate_answers": debate_answers,
        "debate_answer_all_equal": len(set(debate_answers)) <= 1,
        "per_sample_id": per_id,
    }


def write_rubric_only_report(batch_dir: Path, report: dict, seed: int, run_dirs: list[Path]) -> None:
    """rubric_breakdown만 모아 변동성 비교용 JSON (raw 해시 등 제외)."""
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
        "note": "rubric_breakdown만 비교 (3회 등 반복 실행 시 점수 변동성 확인용)",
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


def run_mad_camel_resume(src_dir: Path, cfg_all: dict, meta_model: str) -> None:
    """
    Load a prior Turn_eval run and append MAD debate + CAMEL meta-optimizer outputs into the same folder.
    """
    src_dir = src_dir.resolve()
    runs_path = src_dir / "turn_eval_runs.json"
    ss_path = src_dir / "structural_summary.json"
    opt_path = src_dir / "optimized_prompt.json"
    if not runs_path.is_file():
        raise SystemExit(f"TURN_EVAL_RESUME_FROM: missing {runs_path}")
    if not ss_path.is_file():
        raise SystemExit(f"TURN_EVAL_RESUME_FROM: missing {ss_path}")

    with open(runs_path, encoding="utf-8") as f:
        runs: list[dict] = json.load(f)
    with open(ss_path, encoding="utf-8") as f:
        structural_summary = json.load(f)

    apply_gold_aggregates_to_summary(runs, structural_summary)

    turn_template = ""
    if opt_path.is_file():
        with open(opt_path, encoding="utf-8") as f:
            oj = json.load(f)
        turn_template = (oj.get("original_prompt") or "").strip()
    if not turn_template:
        variant = (os.getenv("TURN_EVAL_PROMPT_VARIANT") or "legacy").strip().lower()
        if variant == "joint":
            turn_template = (cfg_all.get("turn_eval_joint_prompt") or "").strip()
        elif variant == "intent_only":
            turn_template = (cfg_all.get("turn_eval_intent_only_prompt") or "").strip()
            if not turn_template:
                _ip = Path(__file__).resolve().parent / "code" / "utils" / "turn_eval_intent_only_prompt.txt"
                turn_template = _ip.read_text(encoding="utf-8").strip() if _ip.is_file() else ""
        else:
            turn_template = (cfg_all.get("turn_eval_prompt") or "").strip()
    if not turn_template:
        raise SystemExit(
            "Resume: no original_prompt in optimized_prompt.json and no template in config. "
            "Run sync_turn_eval_to_config.py or keep optimized_prompt.json from the Turn_eval run."
        )

    for r in runs:
        rel = r.get("raw_response_file")
        raw = ""
        if rel:
            p = src_dir / rel
            if p.is_file():
                raw = p.read_text(encoding="utf-8")
        r["_raw_response"] = raw

    joint_resume = bool(structural_summary.get("joint_intent_mode"))
    intent_only_resume = bool(structural_summary.get("intent_only_mode"))
    digest = build_turn_eval_digest_for_llm(
        runs,
        joint_intent_mode=joint_resume,
        intent_only_mode=intent_only_resume,
    )
    structural_summary["llm_digest"] = digest
    structural_summary_str = json.dumps(structural_summary, ensure_ascii=False, indent=2)
    with open(ss_path, "w", encoding="utf-8") as f:
        json.dump(structural_summary, f, ensure_ascii=False, indent=2)

    cards = build_summary_cards(runs)
    topic = build_debate_topic(turn_template, cards, digest)
    debate_cfg = debate_config_turn_eval(cfg_all, topic)

    print(f"=== Resume MAD+CAMEL (no Turn_eval) → {src_dir} ===\n")
    print("\n=== MAD debate ===\n")
    debate = Debate(debate_cfg)
    debate_result = debate.run()
    transcript = debate_result.get("transcript", [])

    eval_summary = {
        "Whether there is a preference": debate_result.get("Whether there is a preference", ""),
        "Supported Side": debate_result.get("Supported Side", ""),
        "Reason": debate_result.get("Reason", ""),
        "debate_answer": debate_result.get("debate_answer", ""),
    }

    print("\n=== CAMEL Turn_eval meta-optimizer ===\n")
    optimizer = TurnEvalPromptOptimizerAgent(meta_model, "TurnEvalMeta", temperature=0.7, sleep_time=SLEEP_TIME)
    raw_opt = optimizer.optimize_turn_eval_prompt(
        turn_template, transcript, eval_summary, structural_summary_str
    )
    parsed_opt = parse_optimizer_json(raw_opt)
    optimized_prompt = parsed_opt.get("optimized_system_prompt", turn_template)
    reasoning = parsed_opt.get("reasoning", "")

    with open(src_dir / "debate_transcript.json", "w", encoding="utf-8") as f:
        json.dump(transcript, f, ensure_ascii=False, indent=2)
    if transcript:
        save_debate_transcript_plaintext(src_dir, transcript)
    else:
        (src_dir / "debate_transcript.txt").write_text("(empty)\n", encoding="utf-8")

    with open(src_dir / "debate_topic.txt", "w", encoding="utf-8") as f:
        f.write(topic)

    _debate_keys = (
        "Whether there is a preference",
        "Supported Side",
        "Reason",
        "debate_answer",
        "success",
        "skipped",
        "reason",
    )
    debate_summary = {k: debate_result.get(k, "") for k in _debate_keys}
    with open(src_dir / "debate_result.json", "w", encoding="utf-8") as f:
        json.dump(debate_summary, f, ensure_ascii=False, indent=2)

    with open(src_dir / "raw_meta_optimizer_response.txt", "w", encoding="utf-8") as f:
        f.write(raw_opt if raw_opt else "")

    with open(src_dir / "optimized_prompt.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "node": NODE_NAME,
                "meta_optimizer_model": meta_model,
                "reasoning": reasoning,
                "original_prompt": turn_template,
                "optimized_prompt": optimized_prompt,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    meta_path = src_dir / "run_meta.json"
    meta: dict = {}
    if meta_path.is_file():
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    meta["skip_mad_camel"] = False
    meta["mad_camel_resume"] = {
        "completed_at": datetime.now().isoformat(),
        "resume_mode": True,
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"\nUpdated {src_dir}/ (debate_*, optimized_prompt.json, run_meta.json)\n")


def run_once(
    *,
    out_dir: Path,
    batch_id: str,
    cfg_all: dict,
    turn_template: str,
    sampled: list[dict],
    all_rows_len: int,
    seed: int,
    eval_model: str,
    meta_model: str,
    skip_mad_camel: bool,
    sample_log_line: str | None = None,
    run_meta_extra: dict | None = None,
    joint_intent_mode: bool = False,
    intent_only_mode: bool = False,
) -> None:
    print(f"=== N4 Turn_eval pipeline → {out_dir.name} ===", flush=True)
    print(f"Eval/debate model: {eval_model}", flush=True)
    print(f"Meta optimizer:    {meta_model}", flush=True)
    print(f"Skip MAD+CAMEL:    {skip_mad_camel}", flush=True)
    if intent_only_mode:
        print("Mode: intent-only (predicted_intent+intent_cot vs 골드; 루브릭 없음)", flush=True)
    if sample_log_line:
        print(sample_log_line + "\n", flush=True)
    else:
        print(f"Sample: {len(sampled)} / {all_rows_len} (seed={seed})\n", flush=True)

    runner = TurnEvalRunner(eval_model, "TurnEval", temperature=0, sleep_time=SLEEP_TIME)
    runs: list[dict] = []

    for i, row in enumerate(sampled):
        intent = row["intent"]
        text = row["text"]
        prev_summary = row.get("previous_turns_summary")
        print(
            f"[turn_eval] 턴 {i + 1}/{len(sampled)}  id={row['id']}  intent={intent!r}  → LLM 호출 중...",
            flush=True,
        )
        raw = runner.evaluate(
            turn_template,
            intent,
            text,
            previous_summary=prev_summary if isinstance(prev_summary, str) else None,
        )
        if intent_only_mode:
            report = validate_turn_eval_intent_only_output(raw, gold_intent=intent)
        elif joint_intent_mode:
            report = validate_turn_eval_joint_output(raw, gold_intent=intent)
        else:
            report = validate_turn_eval_output(intent, raw)
        rec: dict = {
            "id": row["id"],
            "intent": intent,
            "text": text,
            "source": row.get("source"),
            "_raw_response": raw,
            "ok": report["ok"],
            "parse_error": report["parse_error"],
            "validation_error": report["validation_error"],
            "parsed": report["parsed"],
            "predicted_intent": report.get("predicted_intent"),
            "intent_match": report.get("intent_match"),
        }
        rg = _normalize_rubric_dict(row.get("rubric_breakdown_gold"))
        if rg:
            rec["rubric_breakdown_gold"] = rg
        tg = _normalize_tier_gold(row.get("tier_gold"))
        if tg:
            rec["tier_gold"] = tg
        runs.append(rec)
        status = "OK" if report["ok"] else (report["validation_error"] or report["parse_error"])
        print(f"[{i + 1:2}/{len(sampled)}] id={row['id']} {intent:<12} {status}", flush=True)

    ok_count = sum(1 for r in runs if r["ok"])
    structural_summary: dict = {
        "total": len(runs),
        "structural_pass": ok_count,
        "structural_fail": len(runs) - ok_count,
        "intent_to_allowed_rubrics": {k: sorted(v) for k, v in sorted(INTENT_TO_RUBRICS.items())},
        "failures": [
            {
                "id": r["id"],
                "intent": r["intent"],
                "validation_error": r["validation_error"],
                "parse_error": r["parse_error"],
            }
            for r in runs
            if not r["ok"]
        ],
    }
    if joint_intent_mode or intent_only_mode:
        with_gold = [r for r in runs if r.get("intent_match") is not None]
        structural_summary["intent_gold_match"] = {
            "count_with_gold": len(with_gold),
            "correct": sum(1 for r in with_gold if r.get("intent_match") is True),
            "wrong": sum(1 for r in with_gold if r.get("intent_match") is False),
            "mismatches": [
                {
                    "id": r["id"],
                    "gold": r["intent"],
                    "predicted": r.get("predicted_intent"),
                }
                for r in with_gold
                if r.get("intent_match") is False
            ],
        }
    if joint_intent_mode:
        structural_summary["joint_intent_mode"] = True
    if intent_only_mode:
        structural_summary["intent_only_mode"] = True
    apply_gold_aggregates_to_summary(runs, structural_summary)
    digest = build_turn_eval_digest_for_llm(
        runs,
        joint_intent_mode=joint_intent_mode,
        intent_only_mode=intent_only_mode,
    )
    structural_summary["llm_digest"] = digest
    structural_summary_str = json.dumps(structural_summary, ensure_ascii=False, indent=2)

    if skip_mad_camel:
        transcript: list = []
        debate_result: dict = {"skipped": True, "reason": "TURN_EVAL_SKIP_MAD_CAMEL"}
        eval_summary = {}
        raw_opt = ""
        optimized_prompt = turn_template
        reasoning = ""
        topic = ""
    else:
        cards = build_summary_cards(runs)
        topic = build_debate_topic(turn_template, cards, digest)
        debate_cfg = debate_config_turn_eval(cfg_all, topic)

        print("\n=== MAD debate ===\n")
        debate = Debate(debate_cfg)
        debate_result = debate.run()
        transcript = debate_result.get("transcript", [])

        eval_summary = {
            "Whether there is a preference": debate_result.get("Whether there is a preference", ""),
            "Supported Side": debate_result.get("Supported Side", ""),
            "Reason": debate_result.get("Reason", ""),
            "debate_answer": debate_result.get("debate_answer", ""),
        }

        print("\n=== CAMEL Turn_eval meta-optimizer ===\n")
        optimizer = TurnEvalPromptOptimizerAgent(meta_model, "TurnEvalMeta", temperature=0.7, sleep_time=SLEEP_TIME)
        raw_opt = optimizer.optimize_turn_eval_prompt(
            turn_template, transcript, eval_summary, structural_summary_str
        )
        parsed_opt = parse_optimizer_json(raw_opt)
        optimized_prompt = parsed_opt.get("optimized_system_prompt", turn_template)
        reasoning = parsed_opt.get("reasoning", "")

    out_dir.mkdir(parents=True, exist_ok=True)

    src0 = (sampled[0].get("source") or "") if sampled else ""
    data_mode = "mt_jsonl" if src0.startswith("mt_jsonl:") else "numbered_json"
    meta = {
        "node": NODE_NAME,
        "timestamp": batch_id,
        "output_dir": str(out_dir).replace("\\", "/"),
        "sample_seed": seed,
        "sample_size": len(sampled),
        "eval_model": eval_model,
        "meta_optimizer_model": meta_model,
        "skip_mad_camel": skip_mad_camel,
        "data_mode": data_mode,
        "prompt_variant": (
            "intent_only"
            if intent_only_mode
            else ("joint" if joint_intent_mode else "legacy")
        ),
    }
    if run_meta_extra:
        meta.update(run_meta_extra)
    with open(out_dir / "run_meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    with open(out_dir / "sampled_items.json", "w", encoding="utf-8") as f:
        json.dump(sampled, f, ensure_ascii=False, indent=2)

    save_turn_eval_raws(out_dir, runs)
    runs_for_json = []
    for r in runs:
        row = {k: v for k, v in r.items() if k != "_raw_response"}
        runs_for_json.append(row)

    with open(out_dir / "turn_eval_runs.json", "w", encoding="utf-8") as f:
        json.dump(runs_for_json, f, ensure_ascii=False, indent=2)

    with open(out_dir / "structural_summary.json", "w", encoding="utf-8") as f:
        json.dump(structural_summary, f, ensure_ascii=False, indent=2)

    with open(out_dir / "debate_transcript.json", "w", encoding="utf-8") as f:
        json.dump(transcript, f, ensure_ascii=False, indent=2)

    if transcript:
        save_debate_transcript_plaintext(out_dir, transcript)
    else:
        (out_dir / "debate_transcript.txt").write_text("(skipped)\n", encoding="utf-8")

    _debate_keys = (
        "Whether there is a preference",
        "Supported Side",
        "Reason",
        "debate_answer",
        "success",
        "skipped",
        "reason",
    )
    debate_summary = {k: debate_result.get(k, "") for k in _debate_keys}
    if not skip_mad_camel:
        with open(out_dir / "debate_topic.txt", "w", encoding="utf-8") as f:
            f.write(topic)

    with open(out_dir / "debate_result.json", "w", encoding="utf-8") as f:
        json.dump(debate_summary, f, ensure_ascii=False, indent=2)

    with open(out_dir / "raw_meta_optimizer_response.txt", "w", encoding="utf-8") as f:
        f.write(raw_opt if raw_opt else "(skipped)\n")

    with open(out_dir / "optimized_prompt.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "node": NODE_NAME,
                "meta_optimizer_model": meta_model,
                "reasoning": reasoning,
                "original_prompt": turn_template,
                "optimized_prompt": optimized_prompt,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"Saved under {out_dir}/\n", flush=True)


def main() -> None:
    print("[turn_eval] 시작 — 설정·JSONL 로드 중 (Drive 경로면 수십 초 걸릴 수 있음)...", flush=True)
    resume_raw = (os.getenv("TURN_EVAL_RESUME_FROM") or "").strip()
    if resume_raw:
        src = Path(resume_raw)
        if not src.is_dir():
            raise SystemExit(f"TURN_EVAL_RESUME_FROM is not a directory: {src.resolve()}")
        cfg_all = load_config()
        meta_model = os.getenv("GEMINI_META_OPTIMIZER_MODEL", "gemini-2.5-pro")
        run_mad_camel_resume(src, cfg_all, meta_model)
        return

    seed = int(os.getenv("TURN_EVAL_SAMPLE_SEED", "42"))
    sample_n = int(os.getenv("TURN_EVAL_SAMPLE_SIZE", "20"))
    meta_model = os.getenv("GEMINI_META_OPTIMIZER_MODEL", "gemini-2.5-pro")
    repeat = max(1, int(os.getenv("TURN_EVAL_REPEAT", "1")))
    skip_mad = _env_bool("TURN_EVAL_SKIP_MAD_CAMEL")
    mt_jsonl_raw = (os.getenv("TURN_EVAL_MT_JSONL") or "").strip()
    mt_sample_mode = (os.getenv("TURN_EVAL_MT_SAMPLE_MODE") or "random").strip()
    mt_msg_max = max(200, int(os.getenv("TURN_EVAL_MT_MSG_MAX_CHARS", "2000")))
    test_name_raw = (os.getenv("TURN_EVAL_TEST_NAME") or "").strip()

    system_prompt_file = (os.getenv("TURN_EVAL_SYSTEM_PROMPT_FILE") or "").strip()

    cfg_all = load_config()
    variant = (os.getenv("TURN_EVAL_PROMPT_VARIANT") or "legacy").strip().lower()
    if not variant:
        variant = "legacy"
    _prompt_variants = ("legacy", "joint", "intent_only")
    if variant not in _prompt_variants:
        raise SystemExit(f"TURN_EVAL_PROMPT_VARIANT must be one of {_prompt_variants}, got {variant!r}")
    joint_intent = variant == "joint"
    intent_only = variant == "intent_only"
    _intent_only_tpl = Path(__file__).resolve().parent / "code" / "utils" / "turn_eval_intent_only_prompt.txt"
    if system_prompt_file:
        po_path = Path(system_prompt_file)
        if not po_path.is_file():
            raise SystemExit(f"TURN_EVAL_SYSTEM_PROMPT_FILE not found: {po_path.resolve()}")
        turn_template = po_path.read_text(encoding="utf-8").strip()
        if not turn_template:
            raise SystemExit("TURN_EVAL_SYSTEM_PROMPT_FILE is empty")
    elif intent_only:
        turn_template = (cfg_all.get("turn_eval_intent_only_prompt") or "").strip()
        if not turn_template:
            if not _intent_only_tpl.is_file():
                raise SystemExit(
                    f"intent_only: missing turn_eval_intent_only_prompt in config and file {_intent_only_tpl}. "
                    "Run: uv run python code/utils/sync_turn_eval_to_config.py"
                )
            turn_template = _intent_only_tpl.read_text(encoding="utf-8").strip()
        if not turn_template:
            raise SystemExit("turn_eval_intent_only prompt is empty (config or .txt)")
    elif joint_intent:
        turn_template = (cfg_all.get("turn_eval_joint_prompt") or "").strip()
        if not turn_template:
            raise SystemExit(
                "config4all.json missing turn_eval_joint_prompt. "
                "Run: uv run python code/utils/sync_turn_eval_to_config.py"
            )
    else:
        turn_template = cfg_all.get("turn_eval_prompt", "").strip()
        if not turn_template:
            raise SystemExit("config4all.json missing turn_eval_prompt. Run code/utils/sync_turn_eval_to_config.py")

    dataset_name = ""
    if mt_jsonl_raw:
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
        sampled = expand_mt_records_to_eval_rows(sampled_dialogues, max_chars_per_msg=mt_msg_max)
        all_rows_len = len(dialogue_records)
        n_dialogues_sampled = len(sampled_dialogues)
        log_line = (
            f"MT JSONL: {mt_path}\n"
            f"  Dialogues in file: {all_rows_len}, sampled: {n_dialogues_sampled} "
            f"(mode={mt_sample_mode!r}, seed={seed})\n"
            f"  Turn_eval rows (human turns): {len(sampled)}  (max {mt_msg_max} chars/msg in prior context)"
        )
        run_meta_extra = {
            "mt_jsonl": str(mt_path.resolve()),
            "mt_dialogues_sampled": n_dialogues_sampled,
            "mt_sample_mode": mt_sample_mode,
            "mt_msg_max_chars": mt_msg_max,
        }
    else:
        if not MERGED_JSON.is_file():
            raise SystemExit(f"Missing {MERGED_JSON}. Run data/dataset_conversation/merge_intent_datasets.py")
        dataset_name = MERGED_JSON.stem
        with open(MERGED_JSON, encoding="utf-8") as f:
            all_rows = json.load(f)
        sampled = sample_rows(all_rows, sample_n, seed)
        all_rows_len = len(all_rows)
        log_line = None
        run_meta_extra = None

    if system_prompt_file:
        sp_resolved = str(Path(system_prompt_file).resolve())
        if run_meta_extra is None:
            run_meta_extra = {"turn_eval_system_prompt_file": sp_resolved}
        else:
            run_meta_extra = {**run_meta_extra, "turn_eval_system_prompt_file": sp_resolved}

    eval_model = os.getenv("GEMINI_MODEL", MODEL_NAME)

    tag_parts: list[str] = []
    if test_name_raw:
        tag_parts.append(test_name_raw)
    if dataset_name:
        tag_parts.append(dataset_name)
    run_tag = "_".join(_safe_tag_part(p, max_len=28) for p in tag_parts if _safe_tag_part(p, max_len=28))

    print(
        f"[turn_eval] 준비 완료 — 평가 턴 수 {len(sampled)}, repeat={repeat}, 모델={eval_model}",
        flush=True,
    )
    if run_tag:
        print(f"[turn_eval] output tag: {run_tag}", flush=True)

    batch_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dirs: list[Path] = []

    for r in range(repeat):
        repeat_idx = (r + 1) if repeat > 1 else None
        out_dir = turn_eval_run_out_dir(batch_id, repeat_index=repeat_idx, run_tag=run_tag)
        run_once(
            out_dir=out_dir,
            batch_id=batch_id,
            cfg_all=cfg_all,
            turn_template=turn_template,
            sampled=sampled,
            all_rows_len=all_rows_len,
            seed=seed,
            eval_model=eval_model,
            meta_model=meta_model,
            skip_mad_camel=skip_mad,
            sample_log_line=log_line,
            run_meta_extra=run_meta_extra,
            joint_intent_mode=joint_intent,
            intent_only_mode=intent_only,
        )
        run_dirs.append(out_dir)

    if repeat > 1:
        batch_dir = turn_eval_batch_out_dir(batch_id, run_tag=run_tag)
        batch_dir.mkdir(parents=True, exist_ok=True)
        report = build_consistency_report(run_dirs)
        report["sample_seed"] = seed
        report["sample_size"] = len(sampled)
        report["skip_mad_camel"] = skip_mad
        with open(batch_dir / "consistency_report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        write_rubric_only_report(batch_dir, report, seed, run_dirs)
        with open(batch_dir / "batch_meta.json", "w", encoding="utf-8") as f:
            json.dump(
                {
                    "batch_id": batch_id,
                    "repeat": repeat,
                    "run_dirs": [str(d) for d in run_dirs],
                    "consistency_report": str(batch_dir / "consistency_report.json"),
                    "consistency_rubrics_only": str(batch_dir / "consistency_rubrics_only.json"),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
        print(f"Repeat batch summary: {batch_dir}/")
        print(f"  consistency_report.json  (all_rubric_equal={report['all_rubric_equal']}, all_raw_equal={report['all_raw_equal']})")
        print(f"  consistency_rubrics_only.json  (rubric_breakdown 변동만 요약)")
        if not skip_mad:
            print(f"  debate_answer_all_equal={report['debate_answer_all_equal']}  debate_answers={report['debate_answers']!r}")


if __name__ == "__main__":
    print("[turn_eval] import 완료 → main()", flush=True)
    main()
