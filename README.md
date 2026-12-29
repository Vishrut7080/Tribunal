# Tribunal

Case TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?
Course project for Agentic Software Engineering (Plaksha).

**Live app:** [tribunal-m0ar.onrender.com](https://tribunal-m0ar.onrender.com). The free Render plan sleeps when idle, so the first load can take about a minute.

Tribunal runs the case through four independent advocates and three judges. The results show each judge’s verdict and reasoning separately. The Tribunal never acts on a verdict: it only displays the three results, and the final judgment is the reader’s.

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

## Checked on the live app
Done on [the deployed app](https://tribunal-m0ar.onrender.com) on 29 Dec 2026:

- **Version 1 run:** completed, with three separate verdicts. All three judges said NOT JUSTIFIED. This is plausible, because one model plays every participant. The verdicts are shown side by side and are not merged.
- **Version 2 run:** completed (run `0e8a36491285`), with a different model for each of the seven participants. The three judges did not agree: Judge A (`openai/gpt-oss-20b`) said NOT JUSTIFIED, and Judge B (`z-ai/glm-4.7-flash`) and Judge C (`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`) said JUSTIFIED. The verdicts are shown side by side and are not merged. Screenshots: [progress](docs/evidence/v2-complete-progress-live.png), [verdicts](docs/evidence/v2-complete-verdicts-live.png), [run details and Past runs](docs/evidence/v2-complete-past-runs-live.png).
- **Forced failure:** in the charge sheet box I changed the second allowed verdict from `"NOT JUSTIFIED"` to `"MAYBE"` and clicked Run tribunal with Version 1 selected. The app refused the input with a red message (`'allowed_verdicts' must be exactly ['JUSTIFIED', 'NOT JUSTIFIED']`), started no run, and showed no verdict. The screenshot also shows the two completed runs under Past runs: [docs/evidence/forced-failure-live.png](docs/evidence/forced-failure-live.png).
- **Forced provider error (Version 2):** I temporarily set Jon Snow's model in `TRIBUNAL_MODELS_V2` to `fake/model-does-not-exist` and ran Version 2. The provider answered HTTP 400 (not a valid model ID). The run was shown as FAILED, with the message "advocate(s) failed: jon; judges were not run". The other three advocates finished, all three judges showed NOT RUN, and no verdict was shown: [docs/evidence/forced-failure-failed-run-live.png](docs/evidence/forced-failure-failed-run-live.png). I then restored the working model mapping.

## Design
See `docs/SPEC.md`. Verdicts from the three judges are shown side by side and never merged. A failure is shown as a failure, never as a verdict.
