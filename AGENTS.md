# Instructions for coding agents

## Scope and approval
- Follow the requirements in `docs/SRS.md` and the current prompt in `docs/BUILD_PROMPTS.md`.
- Before changing files, explain the plan and wait for the user's explicit **yes**. Make only the one feature requested by that prompt.
- Change only the files named in the current prompt. If another file must change, explain why and ask before editing it.
- Do not implement application code before the user approves the relevant build prompt. Do not silently skip a test or claim a test passed when it was not run.
- After edits, explain every change line by line and give exact test steps and expected results.

## Code quality
- Keep Python code simple, readable, and easy for a student to explain line by line. Prefer small functions and clear names over abstractions or clever tricks.
- Add comments in plain English only when they clarify why code exists. Avoid unnecessary comments and unexplained acronyms.
- Keep responsibilities separated: Streamlit UI in `app.py`, orchestration in `backend.py`, AI interaction in `ai.py`, persistence in `db.py`, and HTTP routes in `api.py`.
- Use Python 3.11+ and standard-library tools where possible. Do not add a framework, service, database, or external retrieval system beyond the fixed project stack.

## Dependencies
- Approved runtime packages: `streamlit`, `openai` (OpenAI-compatible Gemini client), `python-dotenv`, `fastapi`, and `uvicorn` (for local API serving).
- Do not add or upgrade packages unless the user explicitly approves the change. Record approved dependencies in `requirements.txt`.

## Secrets, data, and safety
- Never hard-code, print, commit, or expose API keys, tokens, passwords, or other secrets. Use local `.env` and deployment secrets; keep `.env` ignored by Git. `.env.example` may contain placeholder names only.
- Use only original fictional or public sample game content. Never include real personal data in app content, prompts, tests, logs, or screenshots.
- Treat player input, retrieved passages, and model output as untrusted text. Do not execute them as code or SQL. Validate tool inputs against their documented allowed values and bounds.
- Keep the AI focused on fictional tabletop play and the supplied sample documents; do not make unsupported rules claims or claim a tool succeeded when it did not.

## Database and errors
- Use SQLite and parameterized SQL (`?` placeholders with parameter tuples) for every value derived from input. Never concatenate user text into SQL.
- Enable SQLite foreign keys for each connection, handle expected failures cleanly, and do not display tracebacks, credentials, or raw provider details to players.
- Preserve the SRS contracts for tables, endpoint JSON, and safe AI error responses unless the user explicitly approves a specification change.

## Before finishing a prompt
- Run the exact test described by the prompt when possible and report the observed result honestly.
- Check that only prompt-authorized files changed and no secrets or personal data were added.
- Keep the feature small enough to implement and run in under 30 minutes; if scope appears larger, stop and propose a smaller step instead of expanding it.
