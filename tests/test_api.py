import time

from conftest import FakeClient
from fastapi.testclient import TestClient

from tribunal.app import create_app
from tribunal.llm import LLMError


def make(tmp_path, client=None, factory=None):
    return TestClient(create_app(client_factory=factory or (lambda: client or FakeClient()),
                                 db_path=tmp_path / "t.db"))


def wait(api, rid):
    for _ in range(50):
        r = api.get(f"/api/runs/{rid}").json()
        if r["state"]["status"] != "running":
            return r
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_full_run_stored_and_listed(tmp_path, sheet):
    api = make(tmp_path)
    assert api.get("/api/runs").json() == []  # empty history
    r = api.post("/api/runs", json=sheet); assert r.status_code == 202
    run = wait(api, r.json()["id"])
    assert run["state"]["status"] == "COMPLETE"
    assert len(api.get("/api/runs").json()) == 1


def test_default_sheet_endpoint(tmp_path):
    assert make(tmp_path).get("/api/charge-sheet").json()["case_id"] == "TRB-JS-001"


def test_invalid_sheet_is_422_and_nothing_stored(tmp_path, sheet):
    api = make(tmp_path); sheet["allowed_verdicts"] = ["JUSTIFIED"]
    assert api.post("/api/runs", json=sheet).status_code == 422
    assert api.get("/api/runs").json() == []


def test_missing_provider_config_is_visible_503(tmp_path, sheet):
    def bad():
        raise LLMError("OPENROUTER_API_KEY is not set")
    api = make(tmp_path, factory=bad)
    r = api.post("/api/runs", json=sheet)
    assert r.status_code == 503 and "OPENROUTER_API_KEY" in r.json()["detail"]


def test_forced_provider_failure_shows_as_failed(tmp_path, sheet):
    api = make(tmp_path, FakeClient({"judge_c": LLMError("forced")}))
    run = wait(api, api.post("/api/runs", json=sheet).json()["id"])
    assert run["state"]["status"] == "PARTIAL"
    assert run["state"]["judges"]["judge_c"]["status"] == "failed"
    assert "output" not in run["state"]["judges"]["judge_c"]


def test_unknown_run_404(tmp_path):
    assert make(tmp_path).get("/api/runs/nope").status_code == 404


def test_front_end_served_and_states_not_merged(tmp_path):
    r = make(tmp_path).get("/")
    assert r.status_code == 200
    assert "The verdicts are not merged. The final judgment is yours." in r.text
    assert "innerHTML" not in r.text  # model text is only inserted as text


def test_delete_run(tmp_path, sheet):
    api = make(tmp_path)
    rid = api.post("/api/runs", json=sheet).json()["id"]
    wait(api, rid)
    assert api.delete(f"/api/runs/{rid}").status_code == 204
    assert api.get(f"/api/runs/{rid}").status_code == 404
    assert api.get("/api/runs").json() == []


def test_delete_unknown_run_404(tmp_path):
    assert make(tmp_path).delete("/api/runs/nope").status_code == 404


def test_delete_only_removes_that_run(tmp_path, sheet):
    api = make(tmp_path)
    a = api.post("/api/runs", json=sheet).json()["id"]; wait(api, a)
    b = api.post("/api/runs", json=sheet).json()["id"]; wait(api, b)
    api.delete(f"/api/runs/{a}")
    assert [r["id"] for r in api.get("/api/runs").json()] == [b]
