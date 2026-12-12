"""Isolate the common inspection entry before it reads any geometry."""
from natural_stone_studio.__main__ import _inspect_candidate

_inspect_candidate({}, None, None, require_grade_mix=False)
