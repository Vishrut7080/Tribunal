# Audit trail

Decisions, actions and checks, newest last.

- 2026-12-21: repository created locally; no code yet.
- 2026-12-21: decisions: Python FastAPI (no stack guideline in course files), Render hosting, SQLite storage, OpenRouter provider. Source: user choices.
- 2026-12-21: wrote docs/SPEC.md v0.1 and AGENTS.md from course Session 4 slides and the Jon Snow asset pack. Reviewed by user.
- 2026-12-21: added scripts/extract_assets.py, which extracts the charge sheet and 7 agent profiles verbatim from the asset pack docx (no retyping). Generated data/charge_sheet_TRB-JS-001.json, prompts/{jon,tyrion,daenerys,grey_worm,judge_a,judge_b,judge_c}.md, prompts/output_formats.md.
- 2026-12-21: check: counts match the docx (8 agreed facts, 6 open questions, 6 evidence rules, 7 profiles); profile first and last lines spot-checked.
- 2026-12-21: built back end in src/tribunal: schemas.py (validators), prompts.py, llm.py (OpenRouter), runner.py (run protocol), db.py (SQLite), app.py (FastAPI: /api/charge-sheet, /api/runs). Added requirements.txt, requirements-dev.txt.
- 2026-12-21: decision: retry once only on format failure; provider errors fail at once. Advocate failure marks run FAILED and judges are not run. Judge failures give PARTIAL or FAILED; verdicts are never combined.
- 2026-12-21: check: 36 pytest tests pass (schemas, run protocol, judge isolation, failure paths, API) with a fake LLM client. Mutation check: loosening the verdict check made tests fail, restored. No real LLM call made yet.
- 2026-12-21: dev note: device has Python 3.10, SPEC/AGENTS say 3.11+; code runs on 3.10. Pin Render Python version at deploy time.
- 2026-12-21: added static/index.html (front end: editable charge sheet, per-agent progress, 3 verdicts side by side, red FAILED boxes, collapsed advocates, run history) and .env.example. All model text is inserted as text nodes. Added a test that the page states the verdicts are not merged. 37 tests pass; JS syntax checked with node; page not yet viewed in a browser.
- 2026-12-21: attempted one real run from the assistant sandbox: blocked (403 host not on allow list for OpenRouter). Failure path behaved correctly: advocates failed with reason, judges not_run, no verdict. Real run must be done on the user's machine. TRIBUNAL_MODEL in .env is a free model; may fail JSON format.
- 2026-12-21: added render.yaml (web service, Python 3.11.9, start command uses the app factory, health check /api/charge-sheet, OPENROUTER_API_KEY set only in the Render dashboard). Known limit: the free Render disk is not persistent, so the SQLite file is at /tmp and run history is lost on restart or redeploy. Acceptable for the course demo; state it in the README.
- 2026-12-21: bug found by user: advocate detail panels closed by themselves while a run was polling (page was rebuilt every 1.5 s). Fix: remember opened panels in a Set and restore them after each render; cleared when opening a past run. JS syntax checked; not tested in a browser.
- 2026-12-21: restyled front end (parchment/navy/gold). Red is only for FAILED/errors; JUSTIFIED and NOT JUSTIFIED share one style; judges get identification accents only. Text contrast checked by calculation (all >= 4.5:1). Not viewed in a browser.
- 2026-12-21: added delete of past runs at the owner's request: Store.delete, DELETE /api/runs/{id} (204, 404 if missing), Delete button with confirm() in the history list. This departs from the original spec ('no extra controls'); docs/SPEC.md section 8 updated. 3 new tests.
- 2026-12-21: added CLAUDE.md that imports AGENTS.md, so Claude Code loads the same context file that OpenCode reads. AGENTS.md remains the single source of the rules.
