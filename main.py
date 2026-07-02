"""Run the outer-loop demo end to end.

Usage:
    python main.py                 # default: enough turns to finish
    python main.py --max-turns 2   # starve the loop and watch it escalate
"""

import argparse

from agent import MockFixerAgent
from loop import OuterLoop


def main():
    ap = argparse.ArgumentParser(description="Outer-loop agent harness demo")
    ap.add_argument("--max-turns", type=int, default=8)
    ap.add_argument("--token-budget", type=int, default=6000)
    args = ap.parse_args()

    loop = OuterLoop(
        agent=MockFixerAgent(),
        max_turns=args.max_turns,
        token_budget=args.token_budget,
    )
    result = loop.run("CI run #4217 failed on branch main: 3 tests red in mathkit")

    print("\n" + "=" * 60)
    print(f"outcome      : {result.outcome}")
    print(f"reason       : {result.reason}")
    print(f"turns used   : {result.turns_used}")
    print(f"tokens spent : ~{result.tokens_spent} (mock accounting)")
    print("\ncompacted context the loop carried between turns:")
    for line in result.summaries:
        print(f"  - {line}")
    if result.outcome == "pr_opened":
        print("\nproposed pull request diff:")
        print(result.diff)
    else:
        print("\nwork-in-progress diff at escalation time:")
        print(result.diff or "  (no changes)")


if __name__ == "__main__":
    main()
