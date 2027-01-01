"""Bound cleanup of a completed scoring pool, never the geometry search."""
import threading
from contextlib import contextmanager
from contextvars import ContextVar


idle_scores = ContextVar("idle_scores", default=None)


@contextmanager
def region_scores():
    """Only successful passes of one desktop request may share processes."""
    idle = {}
    token = idle_scores.set(idle)
    try:
        yield
    finally:
        idle_scores.reset(token)
        for pool in idle.values():
            close_scores(pool)



class ScoreCleanupError(RuntimeError):
    """Infrastructure failure: another geometry seed cannot fix shutdown."""


def close_scores(pool, timeout=8., grace=3.):
    # Snapshot this pool's process handles before shutdown drops its references.
    children = tuple((getattr(pool, "_processes", None) or {}).values())
    errors = []

    def finish():
        try:
            pool.shutdown(wait=True, cancel_futures=True)
        except Exception as exc:
            errors.append(exc)

    waiter = threading.Thread(target=finish, daemon=True, name="score-shutdown")
    waiter.start()
    waiter.join(timeout)
    stopped = []
    if waiter.is_alive() or errors:
        for child in children:
            if child.is_alive():
                stopped.append(child.pid)
                child.terminate()
        waiter.join(grace)
        if waiter.is_alive():
            raise ScoreCleanupError("评分进程未能退出")
        if errors:
            raise ScoreCleanupError("评分进程回收失败") from errors[0]
    return stopped


def wait_scores(pending, tasks, deadline, sweep, done, folder, idle=90.):
    """Bound a stalled sweep, not the total time of a progressing sweep."""
    import json
    import time
    from pathlib import Path
    from concurrent.futures import FIRST_COMPLETED, wait
    timeout = min(idle, max(0., deadline-time.monotonic()))
    completed, remaining = wait(pending, timeout=timeout, return_when=FIRST_COMPLETED)
    if completed:
        return completed, remaining
    detail = dict(sweep=sweep+1, completed=done, timeout=timeout,
                  tasks={tasks[f]: ("running" if f.running() else "queued") for f in remaining})
    print("Score wait expired", detail, flush=True)
    if folder is not None:
        Path(folder, "score-stall.json").write_text(json.dumps(detail), encoding="utf8")
    # The caller's finally closes this pool, escalating only for stuck children.
    raise ScoreCleanupError(f"分缝评分第{sweep+1}轮未返回结果，已完成{done}项，原版保留。")
