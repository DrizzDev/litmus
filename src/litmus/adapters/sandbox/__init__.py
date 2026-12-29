"""
Sandboxes: where an agent runs, one fresh sandbox per trial.
"""

from litmus.adapters.sandbox.lock import UvLock
from litmus.adapters.sandbox.script import ScriptSandbox
from litmus.adapters.sandbox.vercel import VercelSandbox

__all__ = ["UvLock", "ScriptSandbox", "VercelSandbox"]
