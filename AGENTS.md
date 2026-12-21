# Context file for coding agents (OpenCode / Claude Code)

Read this and `docs/SPEC.md` at the start of every session.

## Project
Tribunal: 4 advocates and 3 judges (LLMs via OpenRouter) examine case TRB-JS-001. Verdicts are shown separately, never merged.

## Stack and conventions
- Python 3.11+, FastAPI, SQLite (stdlib `sqlite3`), static HTML/JS front end. Tests with pytest.
- Layout: `src/` app code, `prompts/` agent profiles, `data/` charge sheet, `tests/`, `audit/` audit trail, `docs/` specs.
- Secrets only from env vars (`OPENROUTER_API_KEY`); never commit `.env`.

## Hard rules
1. A judge's prompt must never contain another judge's output.
2. Never default or invent a verdict. Parse failure, provider error or timeout = visible FAILED state.
3. Never average, merge or rank verdicts.
4. Evidence: only the charge sheet and the HBO series to S8E6. Guesses labelled as guesses.
5. Prompt profiles are copied from the asset pack verbatim; do not paraphrase them.
6. Do not add UI controls beyond the spec.

## Workflow
Intent -> specification -> context -> plan (read it before coding) -> execute -> verify against SPEC section 9 -> record in `audit/AUDIT.md`.
Append an entry to `audit/AUDIT.md` for every decision, action and check.
Do NOT run `git commit`. The user commits, as sole author. Suggest a commit message at each small milestone.
