# Tribunal

Case TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?
Course project for Agentic Software Engineering (Plaksha).

Status: repository initialised.

## Run locally
```
python -m venv .venv
.venv\Scripts\activate        # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt
copy .env.example .env         # then put your OpenRouter key in .env
uvicorn --app-dir src tribunal.app:create_app --factory --port 8000
```
Open http://localhost:8000. Tests: `pip install -r requirements-dev.txt` then `pytest`.

## Deploy (Render)
`render.yaml` defines the service. Set `OPENROUTER_API_KEY` in the Render dashboard. On the free plan the SQLite file lives in `/tmp`, so run history is lost when the service restarts.

## Design
See `docs/SPEC.md`. Verdicts from the three judges are shown side by side and never merged. A failure is shown as a failure, never as a verdict.

## Versions
Choose the version on the page. **Version 1:** one model plays all 7 participants (`TRIBUNAL_MODEL`). **Version 2:** 7 different models, one per participant. Configure version 2 with `TRIBUNAL_MODELS_V2` (a JSON object, see `data/models_v2.example.json`) or a `data/models_v2.json` file. If version 2 is not configured or the 7 models are not all different, the run does not start and the page shows an error.
