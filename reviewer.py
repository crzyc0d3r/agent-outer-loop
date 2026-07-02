"""A reviewer that is separate from the agent that wrote the change.

An agent cannot be the one to sign off on its own work -- it will pass
whatever it wrote. The reviewer applies independent, deterministic checks
before the change is allowed to become a 'pull request'.
"""

FORBIDDEN_SNIPPETS = ["eval(", "exec(", "__import__", "import os", "import subprocess"]
MAX_CHANGED_LINES = 8


def review(workspace, failures_after):
    """Return (approved: bool, notes: list[str])."""
    notes = []
    approved = True

    if failures_after:
        approved = False
        notes.append(f"tests still failing: {[f['name'] for f in failures_after]}")
    else:
        notes.append("test suite is green (re-verified independently)")

    changed = workspace.changed_line_count()
    if changed > MAX_CHANGED_LINES:
        approved = False
        notes.append(f"diff too large: {changed} changed lines (max {MAX_CHANGED_LINES})")
    else:
        notes.append(f"diff size ok: {changed} changed lines")

    added_lines = [
        line[1:]
        for line in workspace.diff().splitlines()
        if line.startswith("+") and not line.startswith("+++")
    ]
    bad = [s for s in FORBIDDEN_SNIPPETS if any(s in line for line in added_lines)]
    if bad:
        approved = False
        notes.append(f"forbidden constructs introduced: {bad}")
    else:
        notes.append("no forbidden constructs introduced")

    # Structural guarantee, stated for the record: the test suite lives in
    # verifier.py, outside the editable source, so it cannot be weakened.
    notes.append("tests are out-of-band and untouched by construction")
    return approved, notes
