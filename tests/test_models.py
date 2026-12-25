import json

import pytest
from conftest import FakeClient

from tribunal import prompts
from tribunal.models import PARTICIPANTS, ConfigError, normalise_version, resolve_models
from tribunal.runner import run_tribunal

SEVEN = {p: f"vendor{i}/model{i}" for i, p in enumerate(PARTICIPANTS)}


def test_seven_participants():
    assert PARTICIPANTS == prompts.ADVOCATES + prompts.JUDGES and len(PARTICIPANTS) == 7


def test_version_normalised_and_rejected():
    assert normalise_version("1") == 1 and normalise_version(2) == 2
    for bad in ["3", "0", "", "one", None]:
        with pytest.raises(ConfigError):
            normalise_version(bad)


def test_v1_one_model_for_all_seven():
    m = resolve_models(1, env={"TRIBUNAL_MODEL": "x/one"})
    assert set(m) == set(PARTICIPANTS) and set(m.values()) == {"x/one"}


def test_v2_from_env_gives_seven_different_models():
    m = resolve_models(2, env={"TRIBUNAL_MODELS_V2": json.dumps(SEVEN)})
    assert m == SEVEN and len(set(m.values())) == 7


def test_v2_from_file(tmp_path):
    f = tmp_path / "m.json"; f.write_text(json.dumps(SEVEN))
    assert resolve_models(2, env={}, v2_file=f) == SEVEN


def test_v2_not_configured_is_error_not_fallback(tmp_path):
    with pytest.raises(ConfigError, match="not configured"):
        resolve_models(2, env={}, v2_file=tmp_path / "missing.json")


@pytest.mark.parametrize("mutate,msg", [
    (lambda c: c.pop("judge_c"), "missing"),
    (lambda c: c.update(extra="a/b"), "unknown"),
    (lambda c: c.update(jon="  "), "non-empty"),
    (lambda c: c.update(tyrion=c["jon"]), "7 different"),
    (lambda c: c.update(tyrion=c["jon"] + ":free"), "7 different"),   # same model, variant suffix
    (lambda c: c.update(tyrion=c["jon"].upper()), "7 different"),     # case only
])
def test_v2_bad_config_rejected(mutate, msg):
    cfg = dict(SEVEN); mutate(cfg)
    with pytest.raises(ConfigError, match=msg):
        resolve_models(2, env={"TRIBUNAL_MODELS_V2": json.dumps(cfg)})


def test_v2_invalid_json_rejected():
    with pytest.raises(ConfigError, match="not valid JSON"):
        resolve_models(2, env={"TRIBUNAL_MODELS_V2": "{nope"})


def test_runner_v1_calls_all_seven_with_same_model(sheet):
    models = resolve_models(1, env={"TRIBUNAL_MODEL": "x/one"})
    c = FakeClient(); st = run_tribunal(sheet, c, models)
    used = {m for ms in c.models.values() for m in ms}
    assert st["status"] == "COMPLETE" and used == {"x/one"} and len(c.calls) == 7
    assert all(s["model"] == "x/one" for g in ("advocates", "judges") for s in st[g].values())


def test_runner_v2_each_participant_gets_its_own_model(sheet):
    c = FakeClient(); st = run_tribunal(sheet, c, SEVEN, version=2)
    assert st["version"] == 2
    for p in PARTICIPANTS:
        assert c.models[p] == [SEVEN[p]]              # exactly its own model
    assert len({m for ms in c.models.values() for m in ms}) == 7
    for g in ("advocates", "judges"):
        for pid, slot in st[g].items():
            assert slot["model"] == SEVEN[pid]
