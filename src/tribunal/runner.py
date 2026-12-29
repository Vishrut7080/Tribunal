"""Run protocol (SPEC section 7).
Statuses per agent: waiting | running | done | failed | not_run.
Run status: running | COMPLETE | PARTIAL | FAILED. A failure is never turned into a verdict."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from . import prompts
from .llm import LLMError
from .schemas import (ValidationFailure, parse_json, validate_advocate,
                      validate_charge_sheet, validate_judge)


def new_state(version=1, models=None):
    """models: {participant_id: model_id}; recorded on every participant slot."""
    models = models or {}
    return {"status": "running", "version": version,
            "advocates": {a: {"status": "waiting", "model": models.get(a, "")} for a in prompts.ADVOCATES},
            "judges": {j: {"status": "waiting", "model": models.get(j, "")} for j in prompts.JUDGES},
            "error": None}


def _call(client, system, user, validate, model, log=None, who=""):
    """One call plus one retry, only on a format failure (SPEC 7.3). Provider errors fail at once.
    log(record) is called for every call made: the text the model returned, or the error."""
    last = None
    for attempt in (1, 2):
        try:
            text = client.complete(system, user, model)
        except LLMError as e:
            if log:
                log({"kind": "call", "participant": who, "model": model or "", "attempt": attempt,
                     "outcome": "provider_error", "content": str(e)})
            raise
        try:
            out = validate(parse_json(text))
            if log:
                log({"kind": "call", "participant": who, "model": model or "", "attempt": attempt,
                     "outcome": "ok", "content": text})
            return out, None
        except ValidationFailure as e:
            last = str(e)
            if log:
                log({"kind": "call", "participant": who, "model": model or "", "attempt": attempt,
                     "outcome": "format_failure", "content": text})
    return None, f"format failure after retry: {last}"


def _run_agent(slot, client, system, user, validate, lock, emit, log=None, who=""):
    with lock:
        slot["status"] = "running"; emit()
    try:
        out, err = _call(client, system, user, validate, slot.get("model") or None, log, who)
    except LLMError as e:
        out, err = None, f"provider error: {e}"
    except Exception as e:  # never let a bug become a silent result
        out, err = None, f"unexpected error: {type(e).__name__}: {e}"
    with lock:
        if err:
            slot.update(status="failed", error=err)
        else:
            slot.update(status="done", output=out)
        emit()
    return out


def run_tribunal(sheet, client, models=None, state=None, on_update=None, version=1, log=None):
    """models: {participant_id: model_id}. Default: the client's own model for all 7 (version 1)."""
    if models is None:
        models = {p: getattr(client, "model", "") for p in prompts.ADVOCATES + prompts.JUDGES}
    state = state or new_state(version, models)
    lock = threading.Lock()
    if log:
        log({"kind": "sheet_received", "participant": "", "model": "", "attempt": 0, "outcome": "received",
             "content": json.dumps(sheet, ensure_ascii=False)})

    def emit():
        if on_update:
            on_update(state)

    try:
        validate_charge_sheet(sheet)
    except ValidationFailure as e:
        state.update(status="FAILED", error=f"invalid charge sheet: {e}")
        for grp in ("advocates", "judges"):
            for s in state[grp].values():
                s["status"] = "not_run"
        emit()
        return state

    # 1. advocates: independent calls, same charge sheet, no sight of each other
    def adv(aid):
        system, user = prompts.advocate_prompt(aid, sheet)
        return _run_agent(state["advocates"][aid], client, system, user, validate_advocate, lock, emit, log, aid)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(prompts.ADVOCATES, pool.map(adv, prompts.ADVOCATES)))

    failed = [a for a, o in results.items() if o is None]
    if failed:  # SPEC 7.4: never run judges on partial input
        with lock:
            state["status"] = "FAILED"
            state["error"] = "advocate(s) failed: " + ", ".join(failed) + "; judges were not run"
            for s in state["judges"].values():
                s["status"] = "not_run"
            emit()
        return state

    # 2. judges: independent calls, each gets only the charge sheet and the 4 arguments
    def jud(jid):
        system, user = prompts.judge_prompt(jid, sheet, results)
        return _run_agent(state["judges"][jid], client, system, user, validate_judge, lock, emit, log, jid)

    with ThreadPoolExecutor(max_workers=3) as pool:
        outs = list(pool.map(jud, prompts.JUDGES))

    done = sum(o is not None for o in outs)
    with lock:
        state["status"] = "COMPLETE" if done == len(outs) else ("PARTIAL" if done else "FAILED")
        if done != len(outs):
            state["error"] = f"{len(outs) - done} of {len(outs)} judge(s) failed"
        emit()
    return state
