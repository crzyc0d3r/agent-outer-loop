"""The 'repository' under repair.

A tiny module with three seeded bugs, held in memory as source text. The
outer loop edits a working copy (the 'branch') and never touches the
original until review approves the change.
"""

import difflib

BUGGY_SOURCE = '''\
def add(a, b):
    """Return the sum of a and b."""
    return a - b


def is_even(n):
    """Return True when n is even."""
    return n % 2 == 1


def clamp(x, lo, hi):
    """Clamp x into the inclusive range [lo, hi]."""
    return max(x, min(lo, hi))
'''


class Workspace:
    """An in-memory working copy with string-replacement patching."""

    def __init__(self, source=BUGGY_SOURCE):
        self.original = source
        self.source = source

    def apply_patch(self, old, new):
        """Apply a patch as an exact string replacement. Returns False when
        the target snippet is not present (a stale patch)."""
        if old not in self.source:
            return False
        self.source = self.source.replace(old, new, 1)
        return True

    def diff(self):
        """Unified diff between the original and the working copy."""
        return "".join(
            difflib.unified_diff(
                self.original.splitlines(keepends=True),
                self.source.splitlines(keepends=True),
                fromfile="a/mathkit.py",
                tofile="b/mathkit.py",
            )
        )

    def changed_line_count(self):
        return sum(
            1
            for line in self.diff().splitlines()
            if (line.startswith("+") or line.startswith("-"))
            and not line.startswith(("+++", "---"))
        )
