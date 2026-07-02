"""Deterministic verification.

The loop must not take the agent's word that the work is done: the stop
signal comes from running the test suite, a binary check the agent cannot
influence. The tests live here, outside the editable source, so the agent
cannot 'fix' a failure by weakening a test.
"""


def _test_add(ns):
    assert ns["add"](2, 3) == 5, "add(2, 3) should be 5"
    assert ns["add"](-1, 1) == 0, "add(-1, 1) should be 0"


def _test_is_even(ns):
    assert ns["is_even"](4) is True, "is_even(4) should be True"
    assert ns["is_even"](3) is False, "is_even(3) should be False"


def _test_clamp_low(ns):
    assert ns["clamp"](-5, 0, 10) == 0, "clamp(-5, 0, 10) should be 0"


def _test_clamp_high(ns):
    assert ns["clamp"](15, 0, 10) == 10, "clamp(15, 0, 10) should be 10"


def _test_clamp_mid(ns):
    assert ns["clamp"](5, 0, 10) == 5, "clamp(5, 0, 10) should be 5"


TESTS = [
    ("test_add", _test_add),
    ("test_is_even", _test_is_even),
    ("test_clamp_low", _test_clamp_low),
    ("test_clamp_high", _test_clamp_high),
    ("test_clamp_mid", _test_clamp_mid),
]


def run_tests(source):
    """Execute the module source and run every test against it.

    Returns a list of failures: [{"name": ..., "detail": ...}]. An empty
    list means the suite is green.
    """
    namespace = {}
    try:
        exec(source, namespace)  # noqa: S102 - sandboxed demo module
    except Exception as exc:  # module-level breakage fails everything
        return [{"name": "module_load", "detail": f"module failed to load: {exc!r}"}]

    failures = []
    for name, test in TESTS:
        try:
            test(namespace)
        except AssertionError as exc:
            failures.append({"name": name, "detail": str(exc)})
        except Exception as exc:
            failures.append({"name": name, "detail": f"raised {exc!r}"})
    return failures
