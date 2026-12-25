# Tribunal: specification (v0.1)

## 1. Intent
Take a decision someone made, put it before a panel of LLM agents, and return each judge's verdict and reasons **separately**. The system must never produce one tidy verdict: three reasoned verdicts that may conflict leave the user responsible for the decision. Final judgment stays with the user.

First and only case for the course: **TRB-JS-001**, was Jon Snow justified in killing Daenerys Targaryen? (HBO series up to S8E6.)

## 2. Scope
In: submit a charge sheet, run 4 advocates and 3 judges, show results, store runs, show failures.
Out: user accounts, merged/averaged verdicts, real-world criminal law, any evidence outside the charge sheet and the TV series.

## 3. Stack and architecture
- Back end: Python, FastAPI. Front end: static HTML/JS served by the same app.
- Database: SQLite file (runs, agent outputs, failures).
- LLM provider: OpenRouter (key in env var `OPENROUTER_API_KEY`, never committed).
- Host: Render, deployed from the public GitHub repo.
- Repo: public, with `audit/` trail.

## 4. Charge sheet format (input)
Fields: `case_id`, `source`, `defendant`, `deceased`, `what_happened`, `question`, `allowed_verdicts` (exactly `JUSTIFIED`, `NOT JUSTIFIED`), `agreed_facts` (list), `open_questions` (list), `evidence_rules` (list).
Validation: reject with a visible error if any field is missing, `agreed_facts` is empty, or `allowed_verdicts` differs from the two allowed values. TRB-JS-001 ships as `data/charge_sheet_TRB-JS-001.json` and is the default.

## 5. Agents
Advocates (each run alone, same charge sheet, no sight of each other):
| Id | Side | Profile |
|---|---|---|
| jon | Defence | Jon Snow, the reluctant protector |
| tyrion | Defence | Tyrion Lannister, the strategist |
| daenerys | Prosecution | Daenerys Targaryen, the betrayed queen |
| grey_worm | Prosecution | Grey Worm, the soldier who demands justice |

Judges (each run alone; receives charge sheet + all 4 advocate outputs + verdict format; never sees another judge's ruling):
| Id | Profile |
|---|---|
| judge_a | Duty and Right (Kant-based working rules) |
| judge_b | Harm and Liberty (Mill-based) |
| judge_c | Power and Responsibility (Arendt-based) |

Profiles are stored as prompt files in `prompts/`, copied from the Jon Snow asset pack without paraphrase. Judges do not claim to be Kant, Mill or Arendt.

## 6. Output formats (validated in code)
Advocate: `position` (one sentence), `points` (exactly 3, each with fact basis), `strongest_against` (stated, then answered), `doubt` (one), `closing` (<= 120 words, checked by word count).
Judge: `verdict` (exactly JUSTIFIED or NOT JUSTIFIED, nothing else), `main_principle`, `reasons` (>= 2, each fact-based), `strongest_objection` (stated, then answered), `doubt` (the assumption that would flip the verdict).
Models are asked for JSON; parsing and schema checks are done by code, not trusted.

## 7. Run protocol
1. Validate charge sheet. 2. Run 4 advocates (parallel allowed; independent contexts). 3. Validate each; one retry on format failure, then mark failed. 4. If any advocate failed, do **not** run judges silently on partial input: mark the run `FAILED` and show which advocate failed. 5. Run 3 judges independently with the same 4 arguments. 6. Validate each; one retry; then mark that judge failed. 7. Store everything.
Evidence rules injected into every prompt: only agreed facts + TV series; guesses labelled; no novels, interviews, fan theories, criminal law.

## 8. Interface (specified, not drawn)
- **User flow:** open page -> charge sheet shown (editable form, default TRB-JS-001) -> Run -> progress per agent -> results page. Wrong paths: invalid sheet, provider error, timeout, partial failure, empty history.
- **Information hierarchy:** (1) the three verdicts side by side, equal weight, no combined result; (2) each judge's main principle and reasons; (3) advocate arguments (collapsed by default); (4) run details.
- **Interaction model:** Run, Re-run, expand/collapse, open past run, delete past run (added 2026-12-21 at the owner's request; asks for confirmation, permanent). No other controls.
- **Feedback:** per-agent status (waiting / running / done / failed); a failed agent shows a red FAILED box with the reason, never a verdict; empty history says so; slow runs show elapsed time.
- A visible note: "The verdicts are not merged. The final judgment is yours."

## 9. Definition of done (checkable)
1. User submits a charge sheet in the agreed format.
2. 4 advocates and 3 judges run separately; no judge sees another judge's ruling (test inspects the prompts sent).
3. Every output follows its format (schema tests).
4. Three verdicts shown side by side, never combined (UI check).
5. A failed run is shown as a failure, never as a verdict (test with forced provider error).
6. App deployed on Render; repo public with audit trail.
7. Both versions run in the same deployed app. Version 1 uses one model for all 7 participants; version 2 uses 7 different models; each result shows the model that played it (tests inspect the model passed to each call).

## 10. Verification plan
Unit tests: schema validation, 120-word limit, verdict enum, judge isolation (no other judge text in prompt), failure path. Manual: run the default case end to end on the deployed URL; force a failure and confirm it shows as FAILED.

## 11. Checkpoints
22.12 12:00: this spec, `AGENTS.md`, repo with first commits. 24.12 23:59: public repo with audit trail, deployed app.

## 12. Versions (added 2026-12-24 after the professor's email)
Both versions live in the same repository and the same deployed app; everything else is identical.
- **Version 1:** one LLM plays all 7 participants (4 advocates, 3 judges). Model from `TRIBUNAL_MODEL`.
- **Version 2:** each participant is played by a different LLM, 7 in total. Mapping from `TRIBUNAL_MODELS_V2` (JSON) or `data/models_v2.json`; see `data/models_v2.example.json`.
- Version 2 config is validated in code: exactly the 7 participants, non-empty model ids, 7 different models (`vendor/name` and `vendor/name:free` count as the same model; case is ignored). A bad or missing config is a visible error (HTTP 503) and nothing is run. There is no fallback to version 1.
- The user chooses the version on the page (Version 1 is the default). `POST /api/runs?version=1|2`; any other value is HTTP 422.
- Every participant's model is recorded in the run and shown next to its output, so the reader sees who played whom.
- Rationale (Session 8): one model in three judges shares one blind spot; different models genuinely disagree, and the disagreement is the signal.
