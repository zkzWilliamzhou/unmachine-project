"""unmachine: differential diagnosis of ambient machine dependencies.

This is a measurement instrument, not a sandbox and not a security boundary.
"""

__version__ = "0.1.0"
SCHEMA_VERSION = "1"

HERMETIC = "HERMETIC"
DEPENDS_ON = "DEPENDS_ON"
NONDETERMINISTIC = "NONDETERMINISTIC"
INCONCLUSIVE = "INCONCLUSIVE"

EXIT_HERMETIC = 0
EXIT_DEPENDS_ON = 1
EXIT_INCONCLUSIVE = 2
EXIT_NONDETERMINISTIC = 3
EXIT_RECEIPT_INVALID = 4
EXIT_USAGE = 64

__all__ = [
    "__version__", "SCHEMA_VERSION", "HERMETIC", "DEPENDS_ON",
    "NONDETERMINISTIC", "INCONCLUSIVE",
]
