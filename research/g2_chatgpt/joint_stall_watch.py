"""Stop a joint search that is no longer making progress.

The joint search slides a contact along its source curve and re-selects the
seam shapes around it, then measures the whole layout again. On a large
field that measurement is the expensive part, so a search that keeps
evaluating candidates without reducing the number of violations spends its
whole budget on a layout it will never fix.

This module watches the violation count while the search runs and reports
a budget that expires early once the count has stopped falling. The frozen
search asks its budget whether it is finished, so a budget that answers
"yes" stops the search in the same way its own limit does. The layout the
search returns is the best one it found, and the caller can try another
seed.

For the accelerated desktop audit, a window counts fully evaluated
slides instead of repeatedly waiting for a wall-clock interval. Only a
strict improvement after the junction audit restarts that window. The
ordinary execution deadline still applies.

Nothing here changes what the search considers valid. The frozen gate set
still decides every candidate, and a layout that passes is accepted exactly
as before.
"""
import time


class StallBudget:
    """A time budget that can also expire when the search stops improving.

    The frozen joint search compares its elapsed time against this value.
    The comparison is done here, so the search stops when either its own
    limit is reached or the violation count has not fallen for long enough.
    """

    def __init__(self, seconds, patience=45.0, minimum=0.25):
        self.seconds = float(seconds)
        self.patience = float(patience)
        self.minimum = float(minimum)
        self.start = time.monotonic()
        self.completed = 0
        self.last_progress = 0
        self.window = None
        self.best = None
        self.best_at = self.start

    def note(self, violations):
        """Record the violation count of the current candidate.

        A count that is not better than the best one so far is not an
        improvement. The search keeps returning layouts with a few more
        violations than the best it found, and a budget that watched only
        the last count would see that as progress. The best count and the
        time it was reached are therefore what the budget watches.
        """
        count = len(violations) if violations is not None else 0
        if self.best is None or count < self.best:
            self.last_progress = self.completed
            self.best = count
            self.best_at = time.monotonic()
        return self

    def complete(self, failing, junctions_ok):
        self.completed += 1
        if junctions_ok:
            self.note(range(failing))

    @property
    def stalled(self):
        """True when the search has not improved for long enough."""
        if self.window is not None:
            return ((self.best is None or self.best > self.minimum) and
                    self.completed - self.last_progress >= self.window)
        if self.best is None:
            return False
        if time.monotonic() - self.best_at < self.patience:
            return False
        return self.best > self.minimum

    def elapsed(self):
        """The time the search has used."""
        return time.monotonic() - self.start

    def _expired(self):
        """True when the search should stop."""
        return self.stalled

    def __gt__(self, other):
        # The frozen search asks "has my elapsed time passed the budget".
        # The budget is a number of seconds, so the comparison has the same
        # meaning it has there. The stall only ends the search early.
        if self.stalled:
            return True
        return self.elapsed() > float(other)

    def __lt__(self, other):
        # Python asks the other side of a comparison first, so the frozen
        # search's "elapsed > budget" ends up here as "budget < elapsed".
        # The budget is smaller than the elapsed time once the time is up
        # or once the search has stalled.
        if self.stalled:
            return True
        return self.seconds < float(other)

    def __ge__(self, other):
        return not self.__lt__(other)

    def __le__(self, other):
        return not self.__gt__(other)

    def __float__(self):
        return self.seconds

    def __repr__(self):
        return f"StallBudget(seconds={self.seconds:.1f}, best={self.best})"
