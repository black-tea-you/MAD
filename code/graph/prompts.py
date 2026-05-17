"""LangGraph Turn_eval — Per-node prompts loaded from YAML files.

Each graph node has its own file under `code/graph/prompt/` (##name## placeholders).
Override directory: env `TURN_EVAL_PROMPTS_DIR`.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

_PROMPT_DIR_ENV = "TURN_EVAL_PROMPTS_DIR"
_DEFAULT_SUBDIR = "prompt"

# (filename under prompt dir) → exported constant prefix (suffix: _SYSTEM / _USER)
_NODE_FILES: tuple[tuple[str, str], ...] = (
    ("n1_intent_classifier.yaml", "INTENT_CLASSIFY"),
    ("n2_rubric_eval.yaml", "RUBRIC_EVAL"),
    ("n3_summarizer.yaml", "SUMMARY"),
)


def _prompt_dir() -> Path:
    override = os.environ.get(_PROMPT_DIR_ENV)
    if override:
        return Path(override)
    return Path(__file__).resolve().parent / _DEFAULT_SUBDIR


def _load_node_yaml(path: Path) -> tuple[str, str]:
    if not path.is_file():
        raise FileNotFoundError(
            f"Prompt YAML not found: {path} "
            f"(set {_PROMPT_DIR_ENV} to a directory containing node YAML files)"
        )
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise ValueError(f"Top-level YAML must be a mapping: {path}")
    for key in ("system", "user"):
        val = data.get(key)
        if not isinstance(val, str) or not str(val).strip():
            raise KeyError(f"Missing non-empty string {key!r} in {path}")
    system = str(data["system"]).strip()
    user = str(data["user"])
    return system, user


def _load_all_prompts() -> dict[str, str]:
    base = _prompt_dir()
    out: dict[str, str] = {}
    for filename, prefix in _NODE_FILES:
        sys_t, usr_t = _load_node_yaml(base / filename)
        out[f"{prefix}_SYSTEM"] = sys_t
        out[f"{prefix}_USER"] = usr_t
    return out


_VARS = _load_all_prompts()

INTENT_CLASSIFY_SYSTEM = _VARS["INTENT_CLASSIFY_SYSTEM"]
INTENT_CLASSIFY_USER = _VARS["INTENT_CLASSIFY_USER"]
RUBRIC_EVAL_SYSTEM = _VARS["RUBRIC_EVAL_SYSTEM"]
RUBRIC_EVAL_USER = _VARS["RUBRIC_EVAL_USER"]
SUMMARY_SYSTEM = _VARS["SUMMARY_SYSTEM"]
SUMMARY_USER = _VARS["SUMMARY_USER"]
