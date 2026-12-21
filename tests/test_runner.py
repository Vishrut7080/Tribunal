import json

from conftest import FakeClient, good_judge

from tribunal import prompts
from tribunal.llm import LLMError
from tribunal.runner import run_tribunal


def test_happy_path_three_separate_verdicts(sheet):
    c = FakeClient()
    st = run_tribunal(sheet, c)
    assert st["status"] == "COMPLETE"
    assert {j: st["judges"][j]["output"]["verdict"] for j in prompts.JUDGES} == {
        "judge_a": "JUSTIFIED", "judge_b": "NOT JUSTIFIED", "judge_c": "JUSTIFIED"}
    assert "verdict" not in st  # nothing merged at run level
    assert len(c.calls) == 7


def test_advocates_get_same_sheet_and_no_other_advocate_text(sheet):
    c = FakeClient(); run_tribunal(sheet, c)
    adv_calls = [x for x in c.calls if x[0] in prompts.ADVOCATES]
    assert len(adv_calls) == 4
    sheet_txt = prompts.sheet_text(sheet)
    for a, system, user in adv_calls:
        assert sheet_txt in user
        for other in prompts.ADVOCATES:
            assert f"MARK-{other}" not in system + user


def test_judge_never_sees_another_judge(sheet):
    c = FakeClient(); run_tribunal(sheet, c)
    judge_calls = [x for x in c.calls if x[0] in prompts.JUDGES]
    assert len(judge_calls) == 3
    for jid, system, user in judge_calls:
        text = system + user
        for other in prompts.JUDGES:
            if other != jid:
                assert f"MARK-{other}" not in text            # no other ruling
                assert prompts.profile(other) not in text     # no other profile
        for adv in prompts.ADVOCATES:                         # all 4 arguments present
            assert f"MARK-{adv}" in user


def test_provider_error_is_failure_not_verdict(sheet):
    c = FakeClient({"judge_b": LLMError("boom")})
    st = run_tribunal(sheet, c)
    assert st["status"] == "PARTIAL"
    jb = st["judges"]["judge_b"]
    assert jb["status"] == "failed" and "output" not in jb and "boom" in jb["error"]
    assert st["judges"]["judge_a"]["status"] == "done"


def test_all_judges_failing_is_FAILED(sheet):
    c = FakeClient({j: LLMError("down") for j in prompts.JUDGES})
    st = run_tribunal(sheet, c)
    assert st["status"] == "FAILED"
    assert all("output" not in s for s in st["judges"].values())


def test_bad_format_retried_once_then_failed(sheet):
    c = FakeClient({"judge_a": "I think it was JUSTIFIED"})
    st = run_tribunal(sheet, c)
    assert st["judges"]["judge_a"]["status"] == "failed"
    assert len([x for x in c.calls if x[0] == "judge_a"]) == 2  # one retry


def test_bad_format_then_good_retry_succeeds(sheet):
    c = FakeClient({"judge_a": lambda n: "garbage" if n == 1 else json.dumps(good_judge("NOT JUSTIFIED"))})
    st = run_tribunal(sheet, c)
    assert st["judges"]["judge_a"]["output"]["verdict"] == "NOT JUSTIFIED"


def test_advocate_failure_stops_judges(sheet):
    c = FakeClient({"tyrion": LLMError("x")})
    st = run_tribunal(sheet, c)
    assert st["status"] == "FAILED" and "tyrion" in st["error"]
    assert all(s["status"] == "not_run" for s in st["judges"].values())
    assert not [x for x in c.calls if x[0] in prompts.JUDGES]


def test_invalid_sheet_runs_nothing(sheet):
    sheet["agreed_facts"] = []
    c = FakeClient(); st = run_tribunal(sheet, c)
    assert st["status"] == "FAILED" and c.calls == []
