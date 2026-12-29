# Tribunal

Case TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?
Course project for Agentic Software Engineering (Plaksha).

Tribunal runs the case through four independent advocates and three judges. The results show each judge’s verdict and reasoning separately.

## Run locally
```
python -m venv .venv
.venv\Scripts\activate        # Windows; use source .venv/bin/activate elsewhere
pip install -r requirements.txt
copy .env.example .env         # then put your OpenRouter key in .env
uvicorn --app-dir src tribunal.app:create_app --factory --port 8000
```
Open [localhost:8000](http://localhost:8000). To run the tests, install `requirements-dev.txt` and run `python -m pytest`.

## Run both versions

1. Open Tribunal and keep the default charge sheet for **TRB-JS-001**.
2. Select **Version 1** and click **Run tribunal**. All seven participants use the model set in `TRIBUNAL_MODEL`.
3. Select **Version 2** and click **Run tribunal** again. Each participant uses a different model from [the committed mapping](data/models_v2.json). To override the mapping, set `TRIBUNAL_MODELS_V2` to a JSON object with seven distinct OpenRouter model IDs.
4. Check the run status and the model shown for each participant. A completed run shows three separate verdicts. If a participant fails, open their result to see the reason.

## Deploy (Render)
[The Render Blueprint](render.yaml) defines the service. Set `OPENROUTER_API_KEY` in the service’s **Environment** settings. After deployment, open the public URL shown on the service’s dashboard and follow the steps above for both versions.

On the free plan the SQLite file lives in `/tmp`, so the service loses its run history on restart.

## Design
See `docs/SPEC.md`. Verdicts from the three judges are shown side by side and never merged. A failure is shown as a failure, never as a verdict.
