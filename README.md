# agent-outer-loop

A runnable, dependency-free demonstration of **loop engineering** — the loop
*around* the agent loop. The inner loop (model → tool call → result → model,
the [ReAct](https://arxiv.org/abs/2210.03629) pattern) was solved years ago.
The part now being automated is *you*: the human who pastes the failing test
into the agent, reads the fix, reruns the tests, and pastes the next failure
back in. This repo implements that outer loop with every safeguard the human
used to provide, made explicit in code.

## What it does and why

The scenario is a CI failure. A tiny module (`add`, `is_even`, `clamp`) has
three seeded bugs. Instead of a human relaying failures to an agent turn by
turn, an **outer loop**:

1. **Triggers** on an event (a simulated red CI run) — no prompt in between.
2. **Runs turns autonomously**: verifier reports failures → agent proposes a
   patch → the patch is applied on a working copy → repeat.
3. **Stops on a real check, not the agent's word**: the exit condition is a
   deterministic test suite, plus a turn cap and a token budget so the loop
   cannot run forever.
4. **Compacts context every turn**: the agent sees the current failure plus
   one-line summaries of past turns — never full transcripts, because
   context grows every turn and every turn re-sends it (the mock cost
   accounting makes this visible).
5. **Reviews with a separate checker**: the agent cannot approve its own
   work. An independent reviewer re-verifies the tests, bounds the diff
   size, and scans for forbidden constructs before "opening a PR";
   otherwise the run **escalates to a human**.

The "agent" is a deterministic mock (a candidate-patch table) that includes
one plausible-but-wrong fix for `clamp`, so you can watch the loop feed the
new failure back in and iterate — the loop logic is identical to what you
would wrap around a real LLM. The tests live outside the editable source,
so the agent structurally cannot weaken them.

Related reading: [ReAct (arXiv:2210.03629)](https://arxiv.org/abs/2210.03629)
and Anthropic's [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents).

## Code map

| File | Responsibility |
|---|---|
| `workspace.py` | The in-memory "repo": buggy source, branch-style working copy, string patching, unified diff, changed-line counting. |
| `verifier.py` | The deterministic stop signal: the test suite, executed against the working copy; lives out-of-band so it can't be edited by the agent. |
| `agent.py` | The mock coding agent: failure + compacted context in, candidate patch out (with a deliberately wrong first attempt for `clamp`). |
| `reviewer.py` | The separate review gate: re-verifies tests, bounds diff size, scans added lines for forbidden constructs. |
| `loop.py` | The outer loop itself: trigger, turn loop, stop conditions (green suite / turn cap / token budget), context compaction, escalation, PR handoff. |
| `main.py` | CLI entry point and narrated run. |

## Architecture

```mermaid
flowchart TD
    T[Trigger: CI failure event] --> V[Verifier runs tests]
    V -->|green| RV[Separate reviewer<br/>diff size, safety, re-verify]
    V -->|failures| CAP{turn cap or<br/>token budget hit?}
    CAP -->|yes| E[Escalate to human]
    CAP -->|no| A[Agent proposes patch<br/>sees failure + summaries only]
    A --> P[Apply patch on working copy]
    P --> C[Compact context:<br/>one-line turn summary]
    C --> V
    RV -->|approved| PR[Open pull request<br/>unified diff]
    RV -->|rejected| E
```

## Run it

```bash
python main.py                  # full run: 4 turns, review, PR diff
python main.py --max-turns 2    # starve the loop -> escalates to a human
python main.py --token-budget 300   # blow the budget -> escalates
```

No dependencies beyond the Python standard library (`requirements.txt` is
empty on purpose).

## The trade-offs this demo makes visible

- The stop must be a real check: the loop would otherwise stop on a "fix"
  while tests still fail (watch turn 3, where the agent's first `clamp`
  patch passes one test and breaks another).
- Taking the human out means the flexibility to stop, project memory, and
  review all have to exist *in the system* — here as budgets, summaries,
  and `reviewer.py`.
- Cost compounds: every turn re-sends context, which is why the loop
  compacts history and why budgets are first-class stop conditions.
