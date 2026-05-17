"""LangGraph Turn_eval — Batch / concurrent runner.

Supports both *repeat parallelism* (same data, multiple runs for
consistency checking) and *data parallelism* (different conversations
evaluated simultaneously).  Max concurrency is capped by MAX_CONCURRENT.
"""

from __future__ import annotations

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

MAX_CONCURRENT = 5


# ── public API ───────────────────────────────────────────────────────

def run_batch_sync(
    tasks: list[dict],
    graph: Any,
    *,
    max_concurrent: int = MAX_CONCURRENT,
) -> list[dict]:
    """Run *tasks* through *graph* with bounded concurrency (sync entry).

    Each element of *tasks* is a full ``TurnEvalState`` initial dict that
    will be passed to ``graph.invoke()``.

    Returns a list of final states in the same order as *tasks*.
    """
    max_concurrent = min(max(1, max_concurrent), MAX_CONCURRENT)

    if len(tasks) <= 1 or max_concurrent <= 1:
        return [_invoke_one(graph, t, i, len(tasks)) for i, t in enumerate(tasks)]

    return asyncio.run(_run_batch_async(tasks, graph, max_concurrent))


# ── internal ─────────────────────────────────────────────────────────

def _invoke_one(graph: Any, task: dict, index: int, total: int) -> dict:
    """Invoke graph for a single task, with progress logging."""
    cid = task.get("conversation_id", "?")
    repeat = task.get("repeat_index")
    label = f"[{index + 1}/{total}] conv={cid}"
    if repeat is not None:
        label += f" repeat={repeat}"

    print(f"\n{'=' * 60}", flush=True)
    print(f"=== Graph run {label} ===", flush=True)
    print(f"{'=' * 60}", flush=True)

    t0 = time.perf_counter()
    result = graph.invoke(task)
    elapsed = time.perf_counter() - t0

    turns = len(result.get("completed_turns") or [])
    print(
        f"=== Done {label}  turns={turns}  elapsed={elapsed:.1f}s ===\n",
        flush=True,
    )
    return result


async def _run_batch_async(
    tasks: list[dict],
    graph: Any,
    max_concurrent: int,
) -> list[dict]:
    """Async orchestrator: run graph invocations in a thread pool."""
    semaphore = asyncio.Semaphore(max_concurrent)
    executor = ThreadPoolExecutor(max_workers=max_concurrent)
    loop = asyncio.get_event_loop()

    total = len(tasks)
    print(
        f"\n[batch] {total} tasks, max_concurrent={max_concurrent}\n",
        flush=True,
    )

    async def _run_one(index: int, task: dict) -> dict:
        async with semaphore:
            return await loop.run_in_executor(
                executor, _invoke_one, graph, task, index, total
            )

    results = await asyncio.gather(
        *[_run_one(i, t) for i, t in enumerate(tasks)]
    )
    executor.shutdown(wait=False)
    return list(results)
