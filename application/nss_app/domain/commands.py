"""Command stack: every user edit is recorded, undoable and journaled."""
from __future__ import annotations

import copy
from typing import Any, Callable, Dict, List

from ..domain.canon import sha256_json
from .project import Project, utc_now


class CommandStack:
    def __init__(self, limit: int = 100) -> None:
        self.limit = limit
        self._undo: List[Dict[str, Any]] = []
        self._redo: List[Dict[str, Any]] = []

    def apply(self, project: Project, label: str, mutate: Callable[[Project], None], actor: str = "WorkBuddy-APP-01") -> Project:
        before = copy.deepcopy(project.state_dict())
        before_journal = list(project.journal)
        before_revision = project.revision
        before_hash = sha256_json(before)
        nxt = Project.from_dict(copy.deepcopy(project.to_dict()))
        mutate(nxt)
        nxt.revision += 1
        nxt.updated_at = utc_now()
        after = nxt.state_dict()
        after_hash = sha256_json(after)
        if after_hash == before_hash:
            return project
        nxt.journal = list(before_journal)
        nxt.journal.append(
            {
                "revision": nxt.revision,
                "parent_revision": before_revision,
                "command_id": f"CMD-{nxt.revision:06d}",
                "label": label,
                "actor": actor,
                "timestamp": utc_now(),
                "before_hash": before_hash,
                "after_hash": after_hash,
                "snapshot": after,
            }
        )
        self._undo.append(
            {
                "label": label,
                "before": before,
                "before_journal": before_journal,
                "before_revision": before_revision,
                "after": after,
                "after_journal": list(nxt.journal),
                "after_revision": nxt.revision,
            }
        )
        if len(self._undo) > self.limit:
            self._undo.pop(0)
        self._redo.clear()
        return nxt

    def undo(self, project: Project) -> Project | None:
        if not self._undo:
            return None
        item = self._undo.pop()
        self._redo.append(item)
        return self._restore(
            project,
            {"state": item["before"], "journal": item["before_journal"], "revision": item["before_revision"], "label": item["label"]},
        )

    def redo(self, project: Project) -> Project | None:
        if not self._redo:
            return None
        item = self._redo.pop()
        self._undo.append(item)
        return self._restore(
            project,
            {"state": item["after"], "journal": item["after_journal"], "revision": item["after_revision"], "label": item["label"]},
        )

    @staticmethod
    def _restore(project: Project, item: dict[str, Any]) -> Project:
        nxt = Project.from_dict(copy.deepcopy(item["state"]))
        nxt.journal = list(item["journal"])
        nxt.revision = int(item["revision"])
        nxt.updated_at = utc_now()
        return nxt

    def undo_labels(self) -> List[str]:
        return [i["label"] for i in self._undo]

    def redo_labels(self) -> List[str]:
        return [i["label"] for i in self._redo]

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
