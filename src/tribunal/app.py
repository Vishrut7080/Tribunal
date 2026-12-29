"""FastAPI app. API under /api; static front end (when present) at /."""
import copy
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import prompts
from .db import Store
from .llm import LLMError, client_from_env
from .models import ConfigError, normalise_version, resolve_models
from .runner import new_state, run_tribunal
from .schemas import ValidationFailure, validate_charge_sheet

STATIC = Path(__file__).resolve().parents[2] / "static"


def create_app(client_factory=None, db_path=None):
    load_dotenv()
    store = Store(db_path or os.environ.get("TRIBUNAL_DB", "tribunal.db"))
    make_client = client_factory or client_from_env
    app = FastAPI(title="Tribunal")

    @app.get("/api/charge-sheet")
    def default_sheet():
        return prompts.load_default_sheet()

    @app.post("/api/runs", status_code=202)
    def start_run(sheet: dict, background: BackgroundTasks, version: str = "1"):
        try:
            validate_charge_sheet(sheet)
        except ValidationFailure as e:  # visible error, nothing is run
            raise HTTPException(422, f"invalid charge sheet: {e}")
        try:
            ver = normalise_version(version)
        except ConfigError as e:
            raise HTTPException(422, str(e))
        try:
            client = make_client()
        except LLMError as e:
            raise HTTPException(503, f"LLM provider not configured: {e}")
        try:
            models = resolve_models(ver)
        except ConfigError as e:  # visible error, nothing is run, no fallback to version 1
            raise HTTPException(503, str(e))
        state = new_state(ver, models)
        rid = store.create(sheet, state, models["jon"] if ver == 1 else "7 different models")

        def work():
            try:
                run_tribunal(copy.deepcopy(sheet), client, models, state, lambda s: store.save_state(rid, s), ver,
                            lambda rec: store.log_call(rid, rec))
            except Exception as e:  # last resort: record as FAILED, never as a result
                state.update(status="FAILED", error=f"run crashed: {type(e).__name__}: {e}")
                store.save_state(rid, state)

        background.add_task(work)
        return {"id": rid}

    @app.get("/api/audit")
    def audit_log(limit: int = 500):
        """Call log: each charge sheet received, each reply returned, and the model that returned it.
        Never contains the API key."""
        return store.calls(max(1, min(limit, 2000)))

    @app.get("/api/runs")
    def list_runs():
        return store.list()

    @app.get("/api/runs/{rid}")
    def get_run(rid: str):
        r = store.get(rid)
        if not r:
            raise HTTPException(404, "run not found")
        return r

    @app.delete("/api/runs/{rid}", status_code=204)
    def delete_run(rid: str):
        # A run still in progress may be deleted too: this also clears runs orphaned by a restart.
        # Its background thread keeps going but its later saves update no row.
        if not store.delete(rid):
            raise HTTPException(404, "run not found")

    if STATIC.exists():
        @app.get("/")
        def index():
            return FileResponse(STATIC / "index.html")
        app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
