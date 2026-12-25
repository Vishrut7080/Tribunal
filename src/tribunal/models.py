"""Which model plays which participant (SPEC section 12).
Version 1: one model plays all 7 participants.
Version 2: 7 different models, one per participant. A bad config is an error, never a silent fallback."""
import json
import os
from pathlib import Path

from . import prompts
from .llm import DEFAULT_MODEL

PARTICIPANTS = prompts.ADVOCATES + prompts.JUDGES
V2_FILE = prompts.ROOT / "data" / "models_v2.json"


class ConfigError(Exception):
    """The requested version cannot be run with the current configuration."""


def normalise_version(v):
    v = str(v).strip()
    if v not in ("1", "2"):
        raise ConfigError(f"version must be 1 or 2, not {v!r}")
    return int(v)


def _family(model):
    """'vendor/name:free' and 'vendor/name' are the same model for the distinctness check."""
    return model.split(":")[0].strip().lower()


def _load_v2(env, v2_file):
    raw = env.get("TRIBUNAL_MODELS_V2")
    src = "TRIBUNAL_MODELS_V2"
    if not raw:
        p = Path(v2_file)
        if not p.exists():
            raise ConfigError("Version 2 is not configured: set TRIBUNAL_MODELS_V2 (JSON) or create "
                              "data/models_v2.json (see data/models_v2.example.json)")
        raw, src = p.read_text(encoding="utf-8"), str(p.name)
    try:
        cfg = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ConfigError(f"Version 2 config ({src}) is not valid JSON: {e}")
    return cfg, src


def resolve_models(version, env=None, v2_file=V2_FILE):
    """Returns {participant_id: model_id} for all 7 participants."""
    env = os.environ if env is None else env
    version = normalise_version(version)
    if version == 1:
        model = (env.get("TRIBUNAL_MODEL") or DEFAULT_MODEL).strip()
        if not model:
            raise ConfigError("Version 1 needs a model: set TRIBUNAL_MODEL")
        return {p: model for p in PARTICIPANTS}

    cfg, src = _load_v2(env, v2_file)
    if not isinstance(cfg, dict):
        raise ConfigError(f"Version 2 config ({src}) must be a JSON object")
    missing = [p for p in PARTICIPANTS if p not in cfg]
    extra = [k for k in cfg if k not in PARTICIPANTS]
    if missing or extra:
        raise ConfigError(f"Version 2 config ({src}) must name exactly the 7 participants "
                          f"{PARTICIPANTS}; missing: {missing}, unknown: {extra}")
    for p in PARTICIPANTS:
        if not isinstance(cfg[p], str) or not cfg[p].strip():
            raise ConfigError(f"Version 2 config ({src}): model for '{p}' must be a non-empty string")
    fams = {}
    for p in PARTICIPANTS:
        fams.setdefault(_family(cfg[p]), []).append(p)
    dup = {f: ps for f, ps in fams.items() if len(ps) > 1}
    if dup:
        raise ConfigError("Version 2 needs 7 different models, but these share a model: "
                          + "; ".join(f"{', '.join(ps)} -> {f}" for f, ps in dup.items()))
    return {p: cfg[p].strip() for p in PARTICIPANTS}
