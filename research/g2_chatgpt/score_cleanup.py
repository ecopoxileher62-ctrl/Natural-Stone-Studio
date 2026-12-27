"""Bound cleanup of a completed scoring pool, never the geometry search."""
import threading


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
