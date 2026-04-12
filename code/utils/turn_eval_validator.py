"""Structural validation for N4 Turn_eval (rubric JSON, no numeric ground truth)."""

from __future__ import annotations

import json
import re
from typing import Any

INTENT_TO_RUBRICS: dict[str, frozenset[str]] = {
    "CREATION": frozenset({"R1", "R2", "R3"}),
    "SETTING": frozenset({"R2", "R3"}),
    "REFINEMENT": frozenset({"R1", "R2", "R3", "R4"}),
    "DEBUGGING": frozenset({"R1", "R2", "R4"}),
    "EXPLORATION": frozenset({"R1", "R2"}),
    "FOLLOW_UP": frozenset({"R4"}),
}

ALLOWED_INTENTS: frozenset[str] = frozenset(INTENT_TO_RUBRICS.keys())


_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def parse_turn_eval_json(raw: str) -> tuple[dict[str, Any] | None, str | None]:
    """Parse model output into a dict. Returns (obj, None) or (None, error)."""
    s = raw.strip()

    def _try_load(candidate: str) -> dict[str, Any] | None:
        t = candidate.strip()
        try:
            obj = json.loads(t)
            if isinstance(obj, dict) and "rubric_breakdown" in obj:
                return obj
        except json.JSONDecodeError:
            pass
        return None

    # Prefer the last fenced block that parses to a dict with rubric_breakdown (CoT + scores).
    blocks = list(_FENCE_RE.finditer(s))
    for m in reversed(blocks):
        got = _try_load(m.group(1))
        if got is not None:
            return got, None

    if s.startswith("```json"):
        s = s[7:]
    elif s.startswith("```"):
        s = s[3:]
    if s.endswith("```"):
        s = s[:-3]
    s = s.strip()
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj, None
        return None, "json_parse_error: root_not_object"
    except json.JSONDecodeError as e:
        m = re.search(r"\{[\s\S]*\}", s)
        if m:
            try:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict):
                    return obj, None
            except json.JSONDecodeError:
                pass
        return None, f"json_parse_error: {e}"


def parse_intent_only_json(raw: str) -> tuple[dict[str, Any] | None, str | None]:
    """Parse model output for intent-only mode: dict with predicted_intent (no rubric_breakdown required)."""
    s = raw.strip()

    def _try_load(candidate: str) -> dict[str, Any] | None:
        t = candidate.strip()
        try:
            obj = json.loads(t)
            if isinstance(obj, dict) and "predicted_intent" in obj:
                return obj
        except json.JSONDecodeError:
            pass
        return None

    blocks = list(_FENCE_RE.finditer(s))
    for m in reversed(blocks):
        got = _try_load(m.group(1))
        if got is not None:
            return got, None

    if s.startswith("```json"):
        s = s[7:]
    elif s.startswith("```"):
        s = s[3:]
    if s.endswith("```"):
        s = s[:-3]
    s = s.strip()
    try:
        obj = json.loads(s)
        if isinstance(obj, dict) and "predicted_intent" in obj:
            return obj, None
        if isinstance(obj, dict):
            return None, "json_parse_error: intent_only_missing_predicted_intent"
        return None, "json_parse_error: root_not_object"
    except json.JSONDecodeError as e:
        m = re.search(r"\{[\s\S]*\}", s)
        if m:
            try:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict) and "predicted_intent" in obj:
                    return obj, None
            except json.JSONDecodeError:
                pass
        return None, f"json_parse_error: {e}"


def validate_rubric_breakdown(intent: str, obj: dict[str, Any]) -> tuple[bool, str]:
    """
    Enforce: only applicable rubric keys for intent, each value int 1..5,
    all applicable keys present exactly (set equality).
    """
    intent_u = (intent or "").strip().upper()
    allowed = INTENT_TO_RUBRICS.get(intent_u)
    if allowed is None:
        return False, f"unknown_intent:{intent_u}"

    rb = obj.get("rubric_breakdown")
    if rb is None or not isinstance(rb, dict):
        return False, "missing_or_invalid_rubric_breakdown"

    keys = set(rb.keys())
    if keys != allowed:
        missing = allowed - keys
        extra = keys - allowed
        parts = []
        if missing:
            parts.append(f"missing={sorted(missing)}")
        if extra:
            parts.append(f"extra={sorted(extra)}")
        return False, "rubric_keys_mismatch:" + ",".join(parts)

    for k in sorted(allowed):
        v = rb[k]
        if not isinstance(v, int) or isinstance(v, bool):
            return False, f"non_integer_score:{k}={v!r}"
        if v < 1 or v > 5:
            return False, f"score_out_of_range:{k}={v}"

    return True, "ok"


def validate_scoring_cot(intent: str, obj: dict[str, Any]) -> tuple[bool, str]:
    """When present, scoring_cot must be a dict with same keys as rubric_breakdown; values must be str."""
    intent_u = (intent or "").strip().upper()
    allowed = INTENT_TO_RUBRICS.get(intent_u)
    if allowed is None:
        return False, f"unknown_intent:{intent_u}"

    rb = obj.get("rubric_breakdown")
    if not isinstance(rb, dict):
        return False, "missing_or_invalid_rubric_breakdown"

    cot = obj.get("scoring_cot")
    if cot is None:
        return False, "missing_scoring_cot"
    if not isinstance(cot, dict):
        return False, "scoring_cot_not_object"

    rb_keys = set(rb.keys())
    cot_keys = set(cot.keys())
    if cot_keys != rb_keys:
        return False, "scoring_cot_keys_mismatch_rubric_breakdown"

    for k in sorted(allowed):
        v = cot[k]
        if not isinstance(v, str) or not v.strip():
            return False, f"scoring_cot_empty_or_non_string:{k}"

    return True, "ok"


def validate_turn_eval_output(intent: str, raw_response: str) -> dict[str, Any]:
    """Single entry point: parse + validate. Returns a report dict."""
    obj, err = parse_turn_eval_json(raw_response)
    if obj is None:
        return {
            "ok": False,
            "parse_error": err,
            "parsed": None,
            "validation_error": err,
            "predicted_intent": None,
            "intent_match": None,
        }
    ok, msg = validate_rubric_breakdown(intent, obj)
    if not ok:
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": msg,
            "predicted_intent": None,
            "intent_match": None,
        }
    ok2, msg2 = validate_scoring_cot(intent, obj)
    return {
        "ok": ok2,
        "parse_error": None,
        "parsed": obj,
        "validation_error": None if ok2 else msg2,
        "predicted_intent": None,
        "intent_match": None,
    }


def validate_turn_eval_intent_only_output(
    raw_response: str,
    *,
    gold_intent: str | None = None,
) -> dict[str, Any]:
    """
    Intent classification only: predicted_intent + intent_cot. No rubric_breakdown.
    If gold_intent is set, report intent_match.
    """
    obj, err = parse_intent_only_json(raw_response)
    if obj is None:
        return {
            "ok": False,
            "parse_error": err,
            "parsed": None,
            "validation_error": err,
            "predicted_intent": None,
            "intent_match": None,
        }

    raw_pi = obj.get("predicted_intent")
    if not isinstance(raw_pi, str) or not raw_pi.strip():
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": "missing_or_invalid_predicted_intent",
            "predicted_intent": None,
            "intent_match": None,
        }
    pi_u = raw_pi.strip().upper()
    if pi_u not in ALLOWED_INTENTS:
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": f"invalid_predicted_intent:{pi_u}",
            "predicted_intent": pi_u,
            "intent_match": None,
        }

    ic = obj.get("intent_cot")
    if not isinstance(ic, str) or not ic.strip():
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": "missing_or_empty_intent_cot",
            "predicted_intent": pi_u,
            "intent_match": _intent_match_bool(gold_intent, pi_u),
        }

    return {
        "ok": True,
        "parse_error": None,
        "parsed": obj,
        "validation_error": None,
        "predicted_intent": pi_u,
        "intent_match": _intent_match_bool(gold_intent, pi_u),
    }


def validate_turn_eval_joint_output(
    raw_response: str,
    *,
    gold_intent: str | None = None,
) -> dict[str, Any]:
    """
    Intent + rubrics in one JSON: validate predicted_intent, intent_cot, then rubrics for that intent.
    If gold_intent is set, report intent_match (does not affect structural ok).
    """
    obj, err = parse_turn_eval_json(raw_response)
    if obj is None:
        return {
            "ok": False,
            "parse_error": err,
            "parsed": None,
            "validation_error": err,
            "predicted_intent": None,
            "intent_match": None,
        }

    raw_pi = obj.get("predicted_intent")
    if not isinstance(raw_pi, str) or not raw_pi.strip():
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": "missing_or_invalid_predicted_intent",
            "predicted_intent": None,
            "intent_match": None,
        }
    pi_u = raw_pi.strip().upper()
    if pi_u not in ALLOWED_INTENTS:
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": f"invalid_predicted_intent:{pi_u}",
            "predicted_intent": pi_u,
            "intent_match": None,
        }

    ic = obj.get("intent_cot")
    if not isinstance(ic, str) or not ic.strip():
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": "missing_or_empty_intent_cot",
            "predicted_intent": pi_u,
            "intent_match": _intent_match_bool(gold_intent, pi_u),
        }

    ok, msg = validate_rubric_breakdown(pi_u, obj)
    if not ok:
        return {
            "ok": False,
            "parse_error": None,
            "parsed": obj,
            "validation_error": msg,
            "predicted_intent": pi_u,
            "intent_match": _intent_match_bool(gold_intent, pi_u),
        }
    ok2, msg2 = validate_scoring_cot(pi_u, obj)
    return {
        "ok": ok2,
        "parse_error": None,
        "parsed": obj,
        "validation_error": None if ok2 else msg2,
        "predicted_intent": pi_u,
        "intent_match": _intent_match_bool(gold_intent, pi_u),
    }


def _intent_match_bool(gold_intent: str | None, predicted_u: str) -> bool | None:
    if gold_intent is None or not str(gold_intent).strip():
        return None
    return str(gold_intent).strip().upper() == predicted_u
