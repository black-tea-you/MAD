"""LangGraph Turn_eval — Node functions.

Each node receives TurnEvalState and returns a *partial* dict with only
the keys it updates.  The graph reducer merges the update into the state.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# Ensure project root is on sys.path so that `code.utils.*` imports work
# regardless of cwd.
_PROJECT_ROOT = str(Path(__file__).resolve().parents[2])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from code.utils.agent import Agent
from code.utils.turn_eval_validator import (
    INTENT_TO_RUBRICS,
    validate_turn_eval_intent_only_output,
    validate_turn_eval_output,
    validate_scoring_cot,
)
from code.graph.prompts import (
    INTENT_CLASSIFY_SYSTEM,
    INTENT_CLASSIFY_USER,
    RUBRIC_EVAL_SYSTEM,
    RUBRIC_EVAL_USER,
    SUMMARY_SYSTEM,
    SUMMARY_USER,
)


# ── helpers ──────────────────────────────────────────────────────────

def _normalize_rubric_dict(d: object) -> dict[str, int] | None:
    """Keep only R1-R4 with int scores 1..5 (same logic as legacy pipeline)."""
    import re
    _KEY_RE = re.compile(r"^R[1-4]$", re.IGNORECASE)
    if not isinstance(d, dict) or not d:
        return None
    out: dict[str, int] = {}
    for k, v in d.items():
        kk = str(k).strip().upper()
        if not _KEY_RE.match(kk):
            continue
        try:
            iv = int(v)
        except (TypeError, ValueError):
            continue
        if 1 <= iv <= 5:
            out[kk] = iv
    return out if out else None


def _call_llm(
    model: str,
    name: str,
    system_prompt: str,
    user_content: str,
    temperature: float = 0,
    sleep_time: float = 0,
) -> str:
    """Thin wrapper: create a one-shot Agent, call, return raw text."""
    agent = Agent(model, name, temperature, sleep_time)
    agent.set_meta_prompt(system_prompt)
    agent.add_event(user_content)
    return agent.ask()


# ── Node: prepare_turn ───────────────────────────────────────────────

def prepare_turn(state: dict) -> dict:
    """Extract current-turn data from the conversation for downstream nodes."""
    idx = state["current_turn_idx"]
    ig = state["intent_gold_list"][idx]

    turn_number = ig["turn"]
    human_index = ig["human_index"]
    gold_intent = (ig.get("intent") or "").strip().upper()

    conversations = state["conversations"]
    current_text = (conversations[human_index].get("value") or "").strip()

    tier_gold = state.get("tier_gold_map", {}).get(turn_number)

    turn_key = f"{state['conversation_id']}#t{turn_number}"
    rubric_gold = state.get("rubric_gold_map", {}).get(turn_key)

    return {
        "current_turn_number": turn_number,
        "current_human_index": human_index,
        "current_text": current_text,
        "current_gold_intent": gold_intent,
        "current_tier_gold": tier_gold,
        "current_rubric_gold": rubric_gold,
    }


# ── Node 1: classify_intent ─────────────────────────────────────────

def classify_intent(state: dict) -> dict:
    """LLM-based intent classification (blind — no gold label given)."""
    prev_summary = state.get("previous_summary") or "(제공 없음)"
    text = state["current_text"]

    user_content = (
        INTENT_CLASSIFY_USER
        .replace("##previous_turns_summary##", prev_summary)
        .replace("##text##", text)
    )

    raw = _call_llm(
        model=state["eval_model"],
        name="IntentClassifier",
        system_prompt=INTENT_CLASSIFY_SYSTEM,
        user_content=user_content,
        temperature=0,
        sleep_time=state.get("sleep_time", 0),
    )

    report = validate_turn_eval_intent_only_output(
        raw, gold_intent=state.get("current_gold_intent")
    )

    predicted = report.get("predicted_intent") or ""
    intent_cot = ""
    if report.get("parsed") and isinstance(report["parsed"], dict):
        intent_cot = report["parsed"].get("intent_cot") or ""

    cid = state.get("conversation_id", "?")
    tn = state.get("current_turn_number", "?")
    gold = state.get("current_gold_intent", "?")
    match_str = "OK" if report.get("intent_match") else "MISMATCH"
    print(
        f"  [Node1-Intent] {cid}#t{tn}  gold={gold}  pred={predicted}  {match_str}",
        flush=True,
    )

    return {
        "predicted_intent": predicted,
        "intent_cot": intent_cot,
    }


# ── Node 2: evaluate_turn ───────────────────────────────────────────

def evaluate_turn(state: dict) -> dict:
    """LLM rubric evaluation using the intent from Node 1."""
    prev_summary = state.get("previous_summary") or "(제공 없음)"
    intent = state["predicted_intent"]
    text = state["current_text"]

    user_content = (
        RUBRIC_EVAL_USER
        .replace("##previous_turns_summary##", prev_summary)
        .replace("##intent##", intent)
        .replace("##text##", text)
    )

    raw = _call_llm(
        model=state["eval_model"],
        name="RubricEvaluator",
        system_prompt=RUBRIC_EVAL_SYSTEM,
        user_content=user_content,
        temperature=0,
        sleep_time=state.get("sleep_time", 0),
    )

    report = validate_turn_eval_output(intent, raw)

    cid = state.get("conversation_id", "?")
    tn = state.get("current_turn_number", "?")
    status = "OK" if report["ok"] else (report["validation_error"] or report["parse_error"])
    print(
        f"  [Node2-Rubric] {cid}#t{tn}  intent={intent}  struct={status}",
        flush=True,
    )

    return {
        "eval_result": {
            "ok": report["ok"],
            "parse_error": report["parse_error"],
            "validation_error": report["validation_error"],
            "parsed": report["parsed"],
            "_raw_response": raw,
        },
    }


# ── Node 3: summarize_previous ──────────────────────────────────────

def summarize_previous(state: dict) -> dict:
    """Incremental LLM summary; also commits current turn to completed_turns."""

    # Build the completed-turn record first
    idx = state["current_turn_idx"]
    cid = state["conversation_id"]
    tn = state["current_turn_number"]
    turn_key = f"{cid}#t{tn}"

    eval_result = state.get("eval_result") or {}
    record: dict[str, Any] = {
        "id": turn_key,
        "intent": state.get("current_gold_intent", ""),
        "text": state.get("current_text", ""),
        "source": f"mt_jsonl:{cid}",
        "ok": eval_result.get("ok", False),
        "parse_error": eval_result.get("parse_error"),
        "validation_error": eval_result.get("validation_error"),
        "parsed": eval_result.get("parsed"),
        "predicted_intent": state.get("predicted_intent"),
        "intent_cot": state.get("intent_cot"),
        "intent_match": (
            state.get("predicted_intent", "").upper()
            == (state.get("current_gold_intent") or "").upper()
            if state.get("current_gold_intent")
            else None
        ),
        "_raw_response": eval_result.get("_raw_response", ""),
    }

    rg = _normalize_rubric_dict(state.get("current_rubric_gold"))
    if rg:
        record["rubric_breakdown_gold"] = rg
    tg = state.get("current_tier_gold")
    if tg:
        record["tier_gold"] = tg

    # Incremental summary via LLM (skip for first turn)
    conversations = state["conversations"]
    human_index = state["current_human_index"]
    new_summary = state.get("previous_summary") or "(제공 없음)"

    # Build latest turn text (human + assistant if exists)
    human_msg = conversations[human_index].get("value") or ""
    assistant_msg = ""
    if human_index + 1 < len(conversations):
        next_turn = conversations[human_index + 1]
        if next_turn.get("from") != "human":
            assistant_msg = next_turn.get("value") or ""

    latest_turn_text = f"[사용자]: {human_msg[:1500]}"
    if assistant_msg:
        latest_turn_text += f"\n[어시스턴트]: {assistant_msg[:1500]}"

    next_idx = idx + 1
    has_more_turns = next_idx < state["turns_total"]

    if has_more_turns:
        prev = state.get("previous_summary") or "(제공 없음)"
        user_content = (
            SUMMARY_USER
            .replace("##prev_summary##", prev)
            .replace("##latest_turn##", latest_turn_text)
        )
        new_summary = _call_llm(
            model=state["eval_model"],
            name="Summarizer",
            system_prompt=SUMMARY_SYSTEM,
            user_content=user_content,
            temperature=0.3,
            sleep_time=state.get("sleep_time", 0),
        ).strip()

        print(
            f"  [Node3-Summary] {cid}#t{tn}  summary_len={len(new_summary)}",
            flush=True,
        )

    return {
        "previous_summary": new_summary,
        "current_turn_idx": next_idx,
        "completed_turns": [record],  # reducer appends to list
    }


# ── finalize_results ─────────────────────────────────────────────────

def finalize_results(state: dict) -> dict:
    """Build structural summary from completed turns (no LLM call)."""
    runs = state.get("completed_turns") or []

    ok_count = sum(1 for r in runs if r.get("ok"))
    with_gold = [r for r in runs if r.get("intent_match") is not None]
    correct_intent = sum(1 for r in with_gold if r.get("intent_match") is True)

    structural_summary: dict[str, Any] = {
        "total": len(runs),
        "structural_pass": ok_count,
        "structural_fail": len(runs) - ok_count,
        "intent_to_allowed_rubrics": {
            k: sorted(v) for k, v in sorted(INTENT_TO_RUBRICS.items())
        },
        "joint_intent_mode": True,
        "intent_gold_match": {
            "count_with_gold": len(with_gold),
            "correct": correct_intent,
            "wrong": len(with_gold) - correct_intent,
            "mismatches": [
                {
                    "id": r["id"],
                    "gold": r["intent"],
                    "predicted": r.get("predicted_intent"),
                }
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

    from run_turn_eval_mad_optimizer import apply_gold_aggregates_to_summary

    apply_gold_aggregates_to_summary(runs, structural_summary)

    cid = state.get("conversation_id", "?")
    print(
        f"  [Finalize] {cid}  turns={len(runs)}  pass={ok_count}  "
        f"intent_match={correct_intent}/{len(with_gold)}",
        flush=True,
    )

    return {
        "eval_result": structural_summary,
    }


# ── routing ──────────────────────────────────────────────────────────

def should_continue(state: dict) -> str:
    """Return the next node name based on whether turns remain."""
    if state["current_turn_idx"] < state["turns_total"]:
        return "prepare_turn"
    return "finalize"
