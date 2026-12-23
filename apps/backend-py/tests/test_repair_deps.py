"""Tests for the launcher's dependency check and repair. pip is never really called."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import repair_deps
from scripts.repair_deps import Problem, find_problem, repair, suspects


class FakePip:
    """Records pip calls and fixes the environment when the right one arrives."""

    def __init__(self, fixed_by: str | None = None, fails: tuple[str, ...] = ()):
        self.calls: list[str] = []
        self.fixed_by = fixed_by
        self.fails = fails

    def __call__(self, *args: str) -> bool:
        self.calls.append(" ".join(args))
        return not any(text in self.calls[-1] for text in self.fails)

    @property
    def fixed(self) -> bool:
        return self.fixed_by is not None and any(self.fixed_by in call for call in self.calls)


@pytest.fixture(autouse=True)
def installed(monkeypatch):
    """Pretend these distributions are installed, with these versions."""
    versions = {"numpy": "2.2.6", "chromadb": "1.5.9", "pypdf": "7.4.2"}
    monkeypatch.setattr(repair_deps, "installed_version", versions.get)
    return versions


def test_healthy_environment_never_calls_pip() -> None:
    pip = FakePip()
    assert repair(lambda: [], pip) is True
    assert pip.calls == []


def test_missing_package_is_installed_with_its_requirement(installed) -> None:
    del installed["pypdf"]
    pip = FakePip(fixed_by="pypdf")
    problem = Problem("pypdf", "No module named 'pypdf'", ["pypdf"])
    assert repair(lambda: [] if pip.fixed else [problem], pip) is True
    assert pip.calls == ["install pypdf>=3.0.0"]


def test_corrupted_package_is_reinstalled_at_the_same_version() -> None:
    pip = FakePip(fixed_by="pypdf==7.4.2")
    problem = Problem("pypdf", "SyntaxError", ["pypdf"])
    assert repair(lambda: [] if pip.fixed else [problem], pip) is True
    assert pip.calls == ["install --force-reinstall --no-deps pypdf==7.4.2"]


def test_corrupted_dependency_is_repaired_instead_of_the_package_using_it() -> None:
    pip = FakePip(fixed_by="numpy==2.2.6")
    problem = Problem("chromadb", "cannot import name", ["numpy", "chromadb"])
    assert repair(lambda: [] if pip.fixed else [problem], pip) is True
    assert pip.calls == ["install --force-reinstall --no-deps numpy==2.2.6"]


def test_next_suspect_is_tried_when_the_first_was_innocent() -> None:
    pip = FakePip(fixed_by="chromadb==1.5.9")
    problem = Problem("chromadb", "cannot import name", ["numpy", "chromadb"])
    assert repair(lambda: [] if pip.fixed else [problem], pip) is True
    assert len(pip.calls) == 2


def test_damaged_install_records_fall_back_to_ignoring_the_old_install() -> None:
    pip = FakePip(fixed_by="--ignore-installed", fails=("--force-reinstall",))
    problem = Problem("pypdf", "SyntaxError", ["pypdf"])
    assert repair(lambda: [] if pip.fixed else [problem], pip) is True


def test_outdated_package_is_upgraded_not_reinstalled() -> None:
    pip = FakePip(fixed_by="pypdf>=3.0.0")
    problem = Problem("pypdf", "version 2.0 does not satisfy >=3.0.0", ["pypdf"], outdated=True)
    assert repair(lambda: [] if pip.fixed else [problem], pip) is True
    assert pip.calls == ["install pypdf>=3.0.0"]


def test_unrepairable_environment_stops_and_explains(capsys) -> None:
    problem = Problem("pypdf", "SyntaxError: broken", ["pypdf"])
    pip = FakePip(fails=("install",))
    assert repair(lambda: [problem], pip) is False
    output = capsys.readouterr().out
    assert "pypdf" in output and "SyntaxError: broken" in output and "internet" in output
    assert len(pip.calls) <= 4


def test_suspects_start_with_the_module_that_broke(tmp_path: Path) -> None:
    frames = [
        str(tmp_path / "chromadb" / "api.py"),
        str(tmp_path / "numpy" / "core" / "x.py"),
        "/usr/lib/python3/ast.py",
    ]
    owners = {"chromadb": ["chromadb"], "numpy": ["numpy"]}
    assert suspects("chromadb", frames, None, owners, [tmp_path]) == ["numpy", "chromadb"]


def test_missing_nested_module_is_the_first_suspect(tmp_path: Path) -> None:
    owners = {"chromadb": ["chromadb"], "numpy": ["numpy"]}
    assert suspects("chromadb", [], "numpy.linalg", owners, [tmp_path])[0] == "numpy"


def test_broken_module_on_disk_is_reported(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "broken_mod.py").write_text("def (", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    problem = find_problem("broken_mod", "broken-mod")
    assert problem is not None and "SyntaxError" in problem.error


def test_every_required_package_is_in_requirements() -> None:
    listed = repair_deps.requirement_lines()
    assert set(repair_deps.REQUIRED.values()) <= set(listed)


def test_the_web_server_is_checked() -> None:
    """Without these the app does not start."""
    assert {"fastapi", "uvicorn"} <= set(repair_deps.REQUIRED)
