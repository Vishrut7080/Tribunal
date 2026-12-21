# Audit trail

Decisions, actions and checks, newest last.

- 2026-12-21: repository created locally; no code yet.
- 2026-12-21: decisions: Python FastAPI (no stack guideline in course files), Render hosting, SQLite storage, OpenRouter provider. Source: user choices.
- 2026-12-21: wrote docs/SPEC.md v0.1 and AGENTS.md from course Session 4 slides and the Jon Snow asset pack. Not yet reviewed by user.
- 2026-12-21: added scripts/extract_assets.py, which extracts the charge sheet and 7 agent profiles verbatim from the asset pack docx (no retyping). Generated data/charge_sheet_TRB-JS-001.json, prompts/{jon,tyrion,daenerys,grey_worm,judge_a,judge_b,judge_c}.md, prompts/output_formats.md.
- 2026-12-21: check: counts match the docx (8 agreed facts, 6 open questions, 6 evidence rules, 7 profiles); profile first and last lines spot-checked.
- 2026-12-21: built back end in src/tribunal: schemas.py (validators), prompts.py, llm.py (OpenRouter), runner.py (run protocol), db.py (SQLite), app.py (FastAPI: /api/charge-sheet, /api/runs). Added requirements.txt, requirements-dev.txt.
- 2026-12-21: decision: retry once only on format failure; provider errors fail at once. Advocate failure marks run FAILED and judges are not run. Judge failures give PARTIAL or FAILED; verdicts are never combined.
- 2026-12-21: check: 36 pytest tests pass (schemas, run protocol, judge isolation, failure paths, API) with a fake LLM client. Mutation check: loosening the verdict check made tests fail, restored. No real LLM call made yet.
- 2026-12-21: dev note: device has Python 3.10, SPEC/AGENTS say 3.11+; code runs on 3.10. Pin Render Python version at deploy time.
