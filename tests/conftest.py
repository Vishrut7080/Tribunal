import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from tribunal import prompts


def good_advocate(tag="x"):
    return {"position": f"Position {tag}.",
            "points": [{"point": f"p{i}", "facts": ["f"]} for i in range(3)],
            "strongest_against": {"stated": "s", "answer": "a"},
            "doubt": "d", "closing": "short closing"}


def good_judge(verdict="JUSTIFIED", tag="x"):
    return {"verdict": verdict, "main_principle": f"principle {tag}",
            "reasons": [{"reason": "r1", "facts": ["f"]}, {"reason": "r2", "facts": ["f"]}],
            "strongest_objection": {"stated": "s", "answer": "a"}, "doubt": "d"}


class FakeClient:
    """Records every prompt. Answers by agent, using the profile heading in the system prompt."""
    model = "fake"

    def __init__(self, overrides=None):
        self.calls = []  # (agent_id, system, user)
        self.models = {}  # agent_id -> list of models it was called with
        self.overrides = overrides or {}

    def agent_of(self, system):
        for a in prompts.ADVOCATES + prompts.JUDGES:
            if system.startswith(prompts.profile(a)):
                return a
        raise AssertionError("unknown agent prompt")

    def complete(self, system, user, model=None):
        a = self.agent_of(system)
        self.calls.append((a, system, user))
        self.models.setdefault(a, []).append(model)
        if a in self.overrides:
            v = self.overrides[a]
            if isinstance(v, Exception):
                raise v
            return v(len([c for c in self.calls if c[0] == a])) if callable(v) else v
        if a in prompts.ADVOCATES:
            return json.dumps(good_advocate(f"MARK-{a}"))
        return json.dumps(good_judge("JUSTIFIED" if a != "judge_b" else "NOT JUSTIFIED", f"MARK-{a}"))


@pytest.fixture
def sheet():
    return prompts.load_default_sheet()
