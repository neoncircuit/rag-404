#!/usr/bin/env python3
"""
Check that the app's dependencies really import, and repair the ones that do not.

Used by run.sh with the virtualenv's Python. Uses only the standard library, because
anything else may be what is broken. Needs the internet only when something must be repaired.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import re
import site
import subprocess
import sys
import traceback
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements.txt"
# Import name -> distribution name, for what the app needs with the default Ollama backend
REQUIRED = {
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "ollama": "ollama",
    "yaml": "pyyaml",
    "numpy": "numpy",
    "psutil": "psutil",
    "pypdf": "pypdf",
    "docx": "python-docx",
    "rank_bm25": "rank-bm25",
    "chromadb": "chromadb",
    "sentence_transformers": "sentence-transformers",
}
MAX_REPAIRS = 8
MARKER = "REPAIR_DEPS_RESULT="


@dataclass
class Problem:
    """A required module that does not work, and the distributions that may be to blame."""

    module: str
    error: str
    suspects: list[str] = field(default_factory=list)
    outdated: bool = False


def requirement_lines() -> dict[str, str]:
    """Map each distribution in requirements.txt to its full requirement line."""
    lines = (line.split("#")[0].strip() for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines())
    return {re.split(r"[<>=!~\[; ]", line)[0].lower(): line for line in lines if line}


def installed_version(name: str) -> str | None:
    """Return the installed version of a distribution, or None if it is not installed."""
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def suspects(
    distribution: str, frames: list[str], missing: str | None, owners: dict[str, list[str]], roots: list[Path]
) -> list[str]:
    """
    List the distributions that may have caused a failed import, most likely first.

    Args:
        distribution: Distribution of the module that was imported.
        frames: File of each traceback frame, outermost first.
        missing: Name of the module that was not found, if that was the error.
        owners: Top-level module name to distribution names.
        roots: Site-packages directories.

    Returns:
        Distinct distribution names, ending with the imported one.
    """
    modules = [missing.split(".")[0]] if missing else []
    for frame in reversed(frames):
        for root in roots:
            if Path(frame).is_relative_to(root):
                modules.append(Path(frame).relative_to(root).parts[0].removesuffix(".py"))
    found = [owners[module][0] for module in modules if module in owners]
    return [name for name in dict.fromkeys(found) if name != distribution] + [distribution]


def find_problem(module: str, distribution: str) -> Problem | None:
    """Import one module and check its version, returning what is wrong, if anything."""
    try:
        importlib.import_module(module)
    except Exception as err:
        frames = [frame.filename for frame in traceback.extract_tb(err.__traceback__)]
        if isinstance(err, SyntaxError) and err.filename:
            frames.append(err.filename)
        missing = err.name if isinstance(err, ModuleNotFoundError) else None
        roots = [Path(path) for path in site.getsitepackages()]
        blamed = suspects(distribution, frames, missing, importlib.metadata.packages_distributions(), roots)
        return Problem(module, f"{type(err).__name__}: {err}", blamed)
    try:
        from pip._vendor.packaging.requirements import Requirement
    except ImportError:
        return None
    wanted = Requirement(requirement_lines()[distribution]).specifier
    version = installed_version(distribution)
    if version is None or wanted.contains(version, prereleases=True):
        return None
    return Problem(module, f"version {version} does not satisfy {wanted}", [distribution], outdated=True)


def _probe(modules: list[str]) -> list[Problem] | None:
    """Check modules in a fresh Python process; None if that process crashed."""
    command = [sys.executable, str(Path(__file__).resolve()), "--probe", *modules]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in result.stdout.splitlines():
        if line.startswith(MARKER):
            return [Problem(**item) for item in json.loads(line.removeprefix(MARKER))]
    return None


def check_environment() -> list[Problem]:
    """Check every required module, one by one if a damaged library crashes Python."""
    problems = _probe(list(REQUIRED))
    if problems is not None:
        return problems
    problems = []
    for module, distribution in REQUIRED.items():
        found = _probe([module])
        problems += [Problem(module, "Python crashed while importing it", [distribution])] if found is None else found
    return problems


def run_pip(*args: str) -> bool:
    """Run pip in this environment, showing its output; True if it succeeded."""
    command = [sys.executable, "-m", "pip", "--disable-pip-version-check", *args]
    return subprocess.run(command).returncode == 0


def _fix(name: str, outdated: bool, pip: Callable[..., bool]) -> None:
    """Install a missing or outdated distribution, or reinstall a damaged one at its current version."""
    version = installed_version(name)
    if version is None or outdated:
        pip("install", requirement_lines().get(name.lower(), name))
        return
    # A plain install would skip it, because pip only looks at the install records
    pinned = f"{name}=={version}"
    if not pip("install", "--force-reinstall", "--no-deps", pinned):
        pip("install", "--ignore-installed", "--no-deps", pinned)


def repair(check: Callable[[], list[Problem]], pip: Callable[..., bool]) -> bool:
    """
    Repair one distribution at a time until every required module works.

    Args:
        check: Returns the current problems.
        pip: Runs pip with the given arguments.

    Returns:
        True if everything works, False if something could not be repaired.
    """
    tried: set[str] = set()
    problems = check()
    while problems and len(tried) < MAX_REPAIRS:
        options = ((item, name) for item in problems for name in item.suspects if name not in tried)
        item, name = next(options, (None, None))
        if item is None:
            break
        print(f"[WARN] {item.module} does not work ({item.error}). Repairing {name}...", flush=True)
        tried.add(name)
        _fix(name, item.outdated, pip)
        problems = check()
    if not problems:
        return True
    print("[ERROR] These dependencies could not be repaired:")
    for item in problems:
        print(f"  - {item.module}: {item.error}")
    print("Repairing needs an internet connection. Check it, then run ./run.sh again.")
    print("If that does not help, rename apps/backend-py/.venv and run ./run.sh from the repo root to build a new one.")
    return False


def main(argv: list[str]) -> int:
    """Run a probe for the parent process, or check and repair the environment."""
    if argv[:1] == ["--probe"]:
        found = [find_problem(module, REQUIRED[module]) for module in argv[1:]]
        print("\n" + MARKER + json.dumps([asdict(item) for item in found if item]))
        return 0
    return 0 if repair(check_environment, run_pip) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
