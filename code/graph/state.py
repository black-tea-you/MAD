"""LangGraph Turn_eval — State schema."""

from __future__ import annotations

from typing import Annotated, Any, Optional, TypedDict

import operator


def _replace(existing: Any, new: Any) -> Any:
    """Reducer: always take the new value (default LangGraph behaviour for non-annotated)."""
    return new


def _append_list(existing: list, new: list) -> list:
    """Reducer: extend the accumulated list with new items."""
    return (existing or []) + (new or [])


class TurnEvalState(TypedDict, total=False):
    """Shared state flowing through the Turn_eval LangGraph.

    Nodes read only the keys they need and return a partial dict with
    only the keys they update.  Annotated fields use custom reducers;
    plain fields use replace semantics (last write wins).
    """

    # ── conversation input (set once at graph invocation) ──
    conversation_id: str
    conversations: list[dict]
    intent_gold_list: list[dict]        # [{turn, intent, human_index}, ...]
    tier_gold_map: dict[int, str]       # {turn_number: tier}
    rubric_gold_map: dict[str, dict]    # {turn_key: {R1: score, ...}}

    # ── loop control ──
    current_turn_idx: int
    turns_total: int

    # ── current-turn scratch (written by prepare_turn) ──
    current_turn_number: int
    current_human_index: int
    current_text: str
    current_gold_intent: str
    current_tier_gold: Optional[str]
    current_rubric_gold: Optional[dict]

    # ── Node 1 output ──
    predicted_intent: str
    intent_cot: str

    # ── Node 2 output ──
    eval_result: dict

    # ── Node 3 output (incremental summary, carried across turns) ──
    previous_summary: str

    # ── accumulated results (append-only via reducer) ──
    completed_turns: Annotated[list[dict], _append_list]

    # ── configuration (set once at graph invocation) ──
    eval_model: str
    sleep_time: float
    repeat_index: Optional[int]
    batch_id: str
    run_tag: str
