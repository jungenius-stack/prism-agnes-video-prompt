#!/usr/bin/env python3
"""Assert that EVERY check in lint_prompt.py can actually fire.

WHY THIS EXISTS
---------------
A check can sit in the code, look alive in review, and never run: its guard may
be unreachable, its probe may never match, or — the measured case — no input in
the suite ever reaches it. On 2026-11-26 a line-coverage run showed 12 of 53
check sites had NEVER fired across every fixture and every official example, and
one of them was dead for the very case its message described.

WHAT IT DOES
------------
Runs every fixture in evals/lint-fixtures/ through lint() under the full matrix of
--format × --mode × --model, records which source lines execute, and reports every
`hard|warn|gsink.append(...)` line that never did. Any unfired site → exit 1.

This proves each check is REACHABLE and MATCHABLE. It does not prove the check is
RIGHT — that is the job of the official-example gate (extract_official_examples.py)
and of each fixture's stated expectation.

Usage:
    python3 scripts/check_sites.py            # report + exit status
    python3 scripts/check_sites.py --quiet    # only print failures
"""

import argparse
import contextlib
import io
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
FIXTURES = SKILL / "evals" / "lint-fixtures"
sys.path.insert(0, str(HERE))
import lint_prompt as L  # noqa: E402

LINT_PATH = str((HERE / "lint_prompt.py").resolve())
FORMATS = ("agnes", "six", "auto", "h3")
MODES = (None, "text", "keyframe", "reference")
MODELS = ("flash", "main")


def site_lines():
    src = pathlib.Path(LINT_PATH).read_text(encoding="utf-8").split("\n")
    return {i + 1: l.strip() for i, l in enumerate(src)
            if re.search(r"\b(hard|warn|gsink|_dur_sink)\.append\(", l)}


def seconds_of(text):
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:秒|s\b|seconds)", text)
    return float(m.group(1)) if m else 12


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    executed = set()

    def tracer(frame, event, arg):
        if event == "call":
            return tracer if frame.f_code.co_filename == LINT_PATH else None
        if event == "line":
            executed.add(frame.f_lineno)
        return tracer

    files = sorted(p for p in FIXTURES.glob("*.txt"))
    sys.settrace(tracer)
    try:
        for f in files:
            text = f.read_text(encoding="utf-8")
            secs = seconds_of(text)
            for fmt in FORMATS:
                for mode in MODES:
                    for model in MODELS:
                        with contextlib.redirect_stderr(io.StringIO()):
                            try:
                                L.lint(text, secs, fmt, mode, model)
                            except Exception:
                                pass
    finally:
        sys.settrace(None)

    sites = site_lines()
    unfired = {n: s for n, s in sites.items() if n not in executed}
    # A multi-line append() call has the `.append(` on its first line; that is the
    # line recorded. Lines inside the call are not separate sites.
    if not args.quiet:
        print(f"fixtures: {len(files)} × formats {len(FORMATS)} × modes {len(MODES)} × models {len(MODELS)}")
        print(f"check sites in lint_prompt.py: {len(sites)}")
        print(f"fired by at least one input:  {len(sites) - len(unfired)}")
    if unfired:
        print(f"NEVER FIRED ({len(unfired)}): a check that no test input can reach is a check that may be dead.")
        for n, s in sorted(unfired.items()):
            print(f"  L{n}: {s[:96]}")
        print("\n→ add a fixture that triggers it, or delete the check if it cannot fire.")
        return 1
    if not args.quiet:
        print("OK: every check site fired at least once.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
