"""LangGraph Turn_eval — Graph definition and compilation."""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from .state import TurnEvalState
from .nodes import (
    classify_intent,
    evaluate_turn,
    finalize_results,
    prepare_turn,
    should_continue,
    summarize_previous,
)


def build_turn_eval_graph() -> StateGraph:
    """Build and compile the Turn_eval state graph.

    Flow::

        prepare_turn → classify_intent → evaluate_turn → summarize_previous
                                                              │
                                                    ┌────────┴────────┐
                                                    │ more turns?     │
                                                    ▼                 ▼
                                              prepare_turn       finalize → END
    """
    g = StateGraph(TurnEvalState)

    g.add_node("prepare_turn", prepare_turn)
    g.add_node("classify_intent", classify_intent)
    g.add_node("evaluate_turn", evaluate_turn)
    g.add_node("summarize_previous", summarize_previous)
    g.add_node("finalize", finalize_results)

    g.set_entry_point("prepare_turn")

    g.add_edge("prepare_turn", "classify_intent")
    g.add_edge("classify_intent", "evaluate_turn")
    g.add_edge("evaluate_turn", "summarize_previous")

    g.add_conditional_edges(
        "summarize_previous",
        should_continue,
        {
            "prepare_turn": "prepare_turn",
            "finalize": "finalize",
        },
    )

    g.add_edge("finalize", END)

    return g.compile()
