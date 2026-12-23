"""Tests for the results endpoints."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.settings import WebSettings
from tests.api_fakes import BASE_URL, FakeServices
from tests.eval_fakes import SECRET, results, write_results


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    """App that reads results from the test's folder."""
    app = create_app(WebSettings(), FakeServices(), evals_folder=tmp_path)
    return TestClient(app, base_url=BASE_URL, raise_server_exceptions=False)


def test_lists_newest_first_and_names_damaged_files(client: TestClient, tmp_path: Path) -> None:
    """A damaged file is named and does not hide the others."""
    write_results(tmp_path)
    reply = client.get("/api/evals").json()
    assert [run["name"] for run in reply["runs"]] == ["20260102-1000_legal", "20260101-1000_legal"]
    assert [run["configs"] for run in reply["runs"]] == [["basic", "full"], [None]]
    assert reply["unreadable"] == ["20260103-1000_legal"]


def test_missing_folder_is_an_empty_list() -> None:
    """A fresh clone has no results."""
    app = create_app(WebSettings(), FakeServices(), evals_folder=Path("/does/not/exist"))
    assert TestClient(app, base_url=BASE_URL).get("/api/evals").json() == {"runs": [], "unreadable": []}


def test_run_has_means_with_their_counts(client: TestClient, tmp_path: Path) -> None:
    """A judge score that is missing lowers the count, and a measure without values is left out."""
    write_results(tmp_path)
    full = client.get("/api/evals/20260102-1000_legal").json()["configs"][1]
    assert full["categories"]["factoid_exact"]["questions"] == 2
    assert full["categories"]["factoid_exact"]["measures"]["faithfulness"] == {"mean": 3.0, "n": 1}
    assert full["categories"]["out_of_scope"]["measures"] == {
        "latency_ms": {"mean": 2000.0, "n": None},
        "refusal_correct": {"mean": 0.5, "n": 2},
    }
    assert full["judge_failures"] == 3


def test_no_error_text_answer_or_path_is_sent(client: TestClient, tmp_path: Path) -> None:
    """Raw errors can hold a path or a key."""
    write_results(tmp_path)
    for path in ("/api/evals", "/api/evals/20260102-1000_legal", "/api/evals/20260101-1000_legal"):
        text = client.get(path).text
        assert SECRET not in text
        assert "data/" not in text
        assert str(tmp_path) not in text


def test_nan_is_a_missing_value(client: TestClient, tmp_path: Path) -> None:
    """Python writes NaN, which browsers cannot read."""
    data = results()
    data["configs"][0]["aggregates"]["overall"]["mean_faithfulness"] = float("nan")
    (tmp_path / "a.json").write_text(json.dumps(data))
    reply = client.get("/api/evals/a")
    assert reply.status_code == 200
    assert "faithfulness" not in reply.json()["configs"][0]["overall"]["measures"]


@pytest.mark.parametrize("name", ["missing", "..%2Fsecret", "20260103-1000_legal", "20260102-1000_legal.json"])
def test_only_listed_names_can_be_read(client: TestClient, tmp_path: Path, name: str) -> None:
    """The name is never used as a path."""
    write_results(tmp_path)
    (tmp_path.parent / "secret.json").write_text(json.dumps(results()))
    reply = client.get(f"/api/evals/{name}")
    assert reply.status_code == 404
    assert reply.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize(
    "text", ["[]", "null", "{}", json.dumps(results(schema_version=2)), json.dumps(results(configs=[{}]))]
)
def test_unusable_files_are_named(client: TestClient, tmp_path: Path, text: str) -> None:
    """Valid JSON of another shape is no server error."""
    (tmp_path / "odd.json").write_text(text)
    assert client.get("/api/evals").json() == {"runs": [], "unreadable": ["odd"]}
