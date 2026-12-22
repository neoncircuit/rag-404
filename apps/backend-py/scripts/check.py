#!/usr/bin/env python3
"""
Local pre-push check script — mirrors CI pipeline.

Runs the same format, lint, and test checks as .github/workflows/ci.yml
so you catch issues before they hit GitHub Actions.

Usage:
    python scripts/check.py               # run all checks
    python scripts/check.py --fix         # auto-fix lint/format issues first
    python scripts/check.py --skip-tests  # lint and format only
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]

GREEN = "\033[92m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _run(cmd: list[str], label: str) -> bool:
    """
    Run a command and report pass/fail.

    Args:
        cmd: Command and arguments to execute.
        label: Human-readable label for the check.

    Returns:
        True if the command exited with code 0.
    """
    print(f"\n{BOLD}Running: {' '.join(cmd)}{RESET}")
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print(f"{GREEN}{BOLD}[PASS]{RESET} {label}")
        return True
    else:
        print(f"{RED}{BOLD}[FAIL]{RESET} {label}")
        return False


def check_format(fix: bool = False) -> bool:
    """
    Check (or auto-fix) code formatting with ruff.

    Args:
        fix: If True, auto-format instead of checking.

    Returns:
        True if formatting passes.
    """
    if fix:
        print(f"\n{BOLD}Auto-formatting...{RESET}")
        subprocess.run([sys.executable, "-m", "ruff", "format", "."])
        return True
    return _run([sys.executable, "-m", "ruff", "format", "--check", "."], "Format check")


def check_lint(fix: bool = False) -> bool:
    """
    Check (or auto-fix) lint issues with ruff.

    Args:
        fix: If True, auto-fix instead of checking.

    Returns:
        True if linting passes.
    """
    if fix:
        print(f"\n{BOLD}Auto-fixing lint issues...{RESET}")
        subprocess.run([sys.executable, "-m", "ruff", "check", "--fix", "."])
        return True
    return _run([sys.executable, "-m", "ruff", "check", "."], "Lint check")


def check_tests() -> bool:
    """
    Run unit tests (excluding integration tests that need Ollama).

    Returns:
        True if all tests pass.
    """
    return _run(
        [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short", "-x", "-m", "not integration"],
        "Unit tests",
    )


def main() -> None:
    """
    Run all pre-push checks and report summary.
    """
    parser = argparse.ArgumentParser(description="Local pre-push checks — mirrors CI pipeline.")
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Auto-fix format and lint issues before checking.",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip test suite (format and lint only).",
    )
    args = parser.parse_args()
    os.chdir(BACKEND_ROOT)

    print(f"{BOLD}{'=' * 60}")
    print("RAG-404 Pre-Push Checks")
    print(f"{'=' * 60}{RESET}")

    results = []

    results.append(check_format(fix=args.fix))
    results.append(check_lint(fix=args.fix))

    if not args.skip_tests:
        results.append(check_tests())

    # Re-check format/lint after fixes to confirm they pass
    if args.fix:
        print(f"\n{BOLD}Re-checking after auto-fix...{RESET}")
        results.append(check_format(fix=False))
        results.append(check_lint(fix=False))

    # Summary
    print(f"\n{BOLD}{'=' * 60}")
    total = len(results)
    passed = sum(results)
    failed = total - passed

    if all(results):
        print(f"{GREEN}{BOLD}All {total} checks passed.{RESET}")
        print(f"{'=' * 60}{RESET}")
        sys.exit(0)
    else:
        print(f"{RED}{BOLD}{failed}/{total} checks failed.{RESET}")
        print(f"{'=' * 60}{RESET}")
        sys.exit(1)


if __name__ == "__main__":
    main()
