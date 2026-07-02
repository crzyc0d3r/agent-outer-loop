"""A mock coding agent.

In a real system this is an LLM call: (failure report + compacted context)
in, candidate patch out. Here it is a small candidate table so the demo is
deterministic and offline -- including a *plausible but wrong* first attempt
for `clamp`, which forces the outer loop to feed the new failure back in and
iterate. The loop logic neither knows nor cares that the agent is mocked.
"""

from collections import defaultdict
from dataclasses import dataclass


@dataclass
class Patch:
    old: str
    new: str
    rationale: str


# Candidate patches per function, tried in order across turns.
CANDIDATES = {
    "add": [
        Patch(
            old="return a - b",
            new="return a + b",
            rationale="add() subtracts; the sum needs the + operator.",
        ),
    ],
    "is_even": [
        Patch(
            old="return n % 2 == 1",
            new="return n % 2 == 0",
            rationale="is_even() tests for odd remainder; even means n % 2 == 0.",
        ),
    ],
    "clamp": [
        # Attempt 1: plausible but wrong -- caps only the upper bound, so
        # the low-side test starts failing and the loop must iterate.
        Patch(
            old="return max(x, min(lo, hi))",
            new="return min(x, hi)",
            rationale="clamp(15, 0, 10) exceeded hi; cap x at the upper bound.",
        ),
        # Attempt 2: correct composition of both bounds.
        Patch(
            old="return min(x, hi)",
            new="return max(lo, min(x, hi))",
            rationale="Cap at hi, then floor at lo, so both bounds hold.",
        ),
    ],
}


def function_for_test(test_name):
    """Map a failing test back to the function it exercises."""
    if test_name.startswith("test_clamp"):
        return "clamp"
    if test_name == "test_add":
        return "add"
    if test_name == "test_is_even":
        return "is_even"
    return None


class MockFixerAgent:
    def __init__(self):
        self.attempts = defaultdict(int)

    def propose_patch(self, failure, context_summaries):
        """Return the next candidate Patch for the failing test, or None
        when the agent is out of ideas (the loop then escalates).

        `context_summaries` is the compacted history the outer loop chose
        to expose -- the agent never sees full transcripts of past turns.
        """
        func = function_for_test(failure["name"])
        if func is None:
            return None
        candidates = CANDIDATES.get(func, [])
        i = self.attempts[func]
        if i >= len(candidates):
            return None
        self.attempts[func] += 1
        return candidates[i]
