"""
Fixed sets: verdicts and their severity, variants, plant kinds and failure kinds.
"""

from litmus.core.constants.failure import FailureKind
from litmus.core.constants.plant import PlantKind
from litmus.core.constants.severity import Severity
from litmus.core.constants.variant import Variant
from litmus.core.constants.verdict import Verdict

__all__ = ["Variant", "Verdict", "Severity", "PlantKind", "FailureKind"]
