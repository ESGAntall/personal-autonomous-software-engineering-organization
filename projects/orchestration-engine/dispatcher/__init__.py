"""Dispatch tracking. It records an invocation the orchestrator supplies. It does not call a subagent."""

from dispatcher.ownership import classify_changes, inspect_worktree
from dispatcher.service import Dispatcher

__all__ = ["Dispatcher", "classify_changes", "inspect_worktree"]
