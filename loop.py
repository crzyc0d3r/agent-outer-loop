"""The outer loop: the automation that replaces the human relay.

The *inner* loop (model -> tool call -> result -> model) has been solved for
years. What this module implements is the loop *around* it:

- a trigger starts the run (here: a simulated CI failure event);
- turns proceed with no human in between;
- the stop condition is a deterministic verifier, not the agent's opinion;
- a turn cap and a token budget bound runaway runs;
- context is compacted every turn (one-line summaries, not transcripts);
- a separate reviewer gates the result into a PR, or escalates to a human.
"""

from dataclasses import dataclass, field

from reviewer import review
from verifier import run_tests
from workspace import Workspace


@dataclass
class LoopResult:
    outcome: str                 # "pr_opened" | "escalated"
    reason: str
    turns_used: int
    tokens_spent: int
    summaries: list = field(default_factory=list)
    diff: str = ""
    review_notes: list = field(default_factory=list)


class OuterLoop:
    def __init__(self, agent, max_turns=8, token_budget=6000, verbose=True):
        self.agent = agent
        self.max_turns = max_turns
        self.token_budget = token_budget
        self.verbose = verbose

    def run(self, trigger_event, workspace=None):
        ws = workspace or Workspace()
        summaries = []       # compacted context: one line per past turn
        tokens_spent = 0
        turn = 0

        self._say(f"[trigger] {trigger_event}")

        while True:
            # --- stop conditions checked *before* spending another turn ---
            failures = run_tests(ws.source)
            if not failures:
                self._say(f"[verify]  suite green after {turn} turn(s); leaving the loop")
                break
            if turn >= self.max_turns:
                return self._escalate(ws, turn, tokens_spent, summaries,
                                      f"turn cap ({self.max_turns}) reached with "
                                      f"{len(failures)} failing test(s)")
            if tokens_spent >= self.token_budget:
                return self._escalate(ws, turn, tokens_spent, summaries,
                                      f"token budget ({self.token_budget}) exhausted")

            turn += 1
            failure = failures[0]
            self._say(f"[turn {turn}] verifier reports {len(failures)} failure(s); "
                      f"first: {failure['name']} - {failure['detail']}")

            # The agent sees only the current failure plus compacted
            # summaries of earlier turns, never full transcripts.
            patch = self.agent.propose_patch(failure, summaries)
            tokens_spent += self._cost(failure, summaries)

            if patch is None:
                return self._escalate(ws, turn, tokens_spent, summaries,
                                      f"agent has no further candidate fix for {failure['name']}")
            if not ws.apply_patch(patch.old, patch.new):
                return self._escalate(ws, turn, tokens_spent, summaries,
                                      f"stale patch: snippet not found for {failure['name']}")

            self._say(f"[turn {turn}] patch applied: {patch.rationale}")

            # Context compaction: keep a one-line summary, drop the rest.
            summaries.append(
                f"turn {turn}: patched for {failure['name']} ({patch.rationale})"
            )

        # --- review gate: a separate checker, not the agent ---------------
        failures_after = run_tests(ws.source)
        approved, notes = review(ws, failures_after)
        for note in notes:
            self._say(f"[review]  {note}")

        if not approved:
            return self._escalate(ws, turn, tokens_spent, summaries,
                                  "reviewer rejected the change")

        self._say("[review]  approved -> opening pull request")
        return LoopResult(
            outcome="pr_opened",
            reason="suite green and review approved",
            turns_used=turn,
            tokens_spent=tokens_spent,
            summaries=summaries,
            diff=ws.diff(),
            review_notes=notes,
        )

    # ------------------------------------------------------------------
    def _escalate(self, ws, turn, tokens_spent, summaries, reason):
        self._say(f"[escalate] {reason} -> flagging for a human")
        return LoopResult(
            outcome="escalated",
            reason=reason,
            turns_used=turn,
            tokens_spent=tokens_spent,
            summaries=summaries,
            diff=ws.diff(),
        )

    @staticmethod
    def _cost(failure, summaries):
        """Mock token accounting: every turn re-sends the (compacted)
        context, so cost grows with history length -- the reason compaction
        and budgets exist at all."""
        context_chars = len(failure["detail"]) + sum(len(s) for s in summaries)
        return 200 + context_chars // 4

    def _say(self, msg):
        if self.verbose:
            print(msg)
