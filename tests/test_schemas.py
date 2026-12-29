import copy
import json

import pytest
from conftest import good_advocate, good_judge

from tribunal.schemas import (ValidationFailure, parse_json, validate_advocate,
                              validate_charge_sheet, validate_judge)


def test_default_sheet_valid(sheet):
    validate_charge_sheet(sheet)


@pytest.mark.parametrize("mutate", [
    lambda s: s.pop("case_id"),
    lambda s: s.update(agreed_facts=[]),
    lambda s: s.update(allowed_verdicts=["JUSTIFIED"]),
    lambda s: s.update(allowed_verdicts=["JUSTIFIED", "NOT JUSTIFIED", "MAYBE"]),
    lambda s: s.update(question="  "),
])
def test_bad_sheets_rejected(sheet, mutate):
    s = copy.deepcopy(sheet); mutate(s)
    with pytest.raises(ValidationFailure):
        validate_charge_sheet(s)


def test_advocate_ok():
    validate_advocate(good_advocate())


@pytest.mark.parametrize("position", [
    "Jon was justified. He acted to protect others.",
    "Did Jon have a choice? He believed he did not.",
    "Jon said “I had no choice.”\nHis doubts remained.",
    "Read charge sheet A. Jon believed he had no choice.",
    "...",
])
def test_advocate_rejects_position_without_exactly_one_sentence(position):
    advocate = good_advocate()
    advocate["position"] = position
    with pytest.raises(ValidationFailure, match="position.*one sentence"):
        validate_advocate(advocate)


@pytest.mark.parametrize("position", [
    "Jon believed no other option would work",
    "Jon acted, e.g. to protect others, after 1.5 days of unrest.",
    "Dr. A. Smith describes the U.S. rule as an analogy.",
])
def test_advocate_accepts_single_position_with_inline_periods(position):
    advocate = good_advocate()
    advocate["position"] = position
    validate_advocate(advocate)


def test_advocate_closing_limit():
    a = good_advocate(); a["closing"] = " ".join(["w"] * 120); validate_advocate(a)
    a["closing"] = " ".join(["w"] * 121)
    with pytest.raises(ValidationFailure):
        validate_advocate(a)


@pytest.mark.parametrize("n", [2, 4])
def test_advocate_exactly_three_points(n):
    a = good_advocate(); a["points"] = [{"point": "p", "facts": ["f"]}] * n
    with pytest.raises(ValidationFailure):
        validate_advocate(a)


def test_advocate_point_needs_facts():
    a = good_advocate(); a["points"][0]["facts"] = []
    with pytest.raises(ValidationFailure):
        validate_advocate(a)


def test_judge_ok():
    validate_judge(good_judge("JUSTIFIED")); validate_judge(good_judge("NOT JUSTIFIED"))


@pytest.mark.parametrize("v", ["justified", "Justified.", " JUSTIFIED", "GUILTY", "", None, "JUSTIFIED because"])
def test_judge_verdict_must_be_exact(v):
    j = good_judge(); j["verdict"] = v
    with pytest.raises(ValidationFailure):
        validate_judge(j)


def test_judge_needs_two_reasons():
    j = good_judge(); j["reasons"] = j["reasons"][:1]
    with pytest.raises(ValidationFailure):
        validate_judge(j)


@pytest.mark.parametrize("item", ["", "  ", None, 3, {"fact": "text"}])
@pytest.mark.parametrize(("factory", "key", "validate"), [
    (good_advocate, "points", validate_advocate),
    (good_judge, "reasons", validate_judge),
])
def test_evidence_lists_require_nonempty_strings(item, factory, key, validate):
    output = factory()
    output[key][0]["facts"].append(item)
    with pytest.raises(ValidationFailure, match="facts.*non-empty string"):
        validate(output)


def test_parse_json_plain_fenced_and_garbage():
    assert parse_json('{"a": 1}') == {"a": 1}
    assert parse_json('Here:\n```json\n{"a": 1}\n```') == {"a": 1}
    for bad in ["", "no json", "{broken", "[1,2]"]:
        with pytest.raises(ValidationFailure):
            parse_json(bad)
