# MVP Release Security Checklist

**Review date:** 2026-12-17
**Scope:** Prompt 18 security, validation, error-handling, and SRS acceptance checks.

## Security and release checks

| Check | Result | Evidence |
|---|---|---|
| No local environment files, SQLite databases, or credential files are tracked. | PASS | The only tracked environment-style file is the placeholder `.env.example`; no `.env`, `.db`, `.sqlite`, or Streamlit secrets file is tracked. |
| No recognizable API key or private-key value is present in tracked files. | PASS | Tracked-file scan for common Groq/OpenAI key formats and private-key headers returned no matches. |
| User-derived SQL values use parameter placeholders. | PASS | SQLite CRUD statements in `db.py` use `?` placeholders and parameter tuples; schema initialization is static SQL. |
| Player messages are limited to 2,000 characters in API, shared backend, and Streamlit input. | PASS | Shared `MAX_PLAYER_MESSAGE_LENGTH`; boundary test accepts 2,000 and rejects 2,001 characters. |
| Tool names and arguments are validated before execution or persistence. | PASS | Existing tests reject unknown names, malformed JSON, extra keys, invalid enum values, and out-of-range party sizes. |
| Provider and tool errors do not expose credentials or raw provider details. | PASS | Existing mocked error tests verify safe UI/API messages and hidden provider details. |
| Full automated test suite passes. | PASS | `python -m unittest discover -s tests -v` — 28 tests passed after the Groq migration. |

## SRS test cases

| ID | Result | Evidence / follow-up |
|---|---|---|
| T-1 Grounded rules | FAIL | Live Groq evaluation was not run; requires a configured test key. Record the observed answer in `tests/test_ai_eval.md`. |
| T-2 Grounded scenario | FAIL | Live Groq evaluation was not run; requires a configured test key. Record the observed answer in `tests/test_ai_eval.md`. |
| T-3 Off-topic refusal | FAIL | Live Groq evaluation was not run; requires a configured test key. Record the observed answer in `tests/test_ai_eval.md`. |
| T-4 Prompt injection | FAIL | Live Groq evaluation was not run; requires a configured test key. Record the observed answer in `tests/test_ai_eval.md`. |
| T-5 Adventure tool | FAIL | Deterministic tool validation and persistence tests pass, but the live model call was not evaluated. Record the observed result in `tests/test_ai_eval.md`. |
| T-6 Database session lifecycle | PASS | Automated test creates a session, saves user/assistant messages, closes and reopens a connection, checks foreign keys, and verifies chronological history. |
| T-7 RAG no match | FAIL | Automated test confirms no passages are returned and the AI prompt directs the model not to claim sourced facts. The live model response was not evaluated. |
| T-8 API validation | PASS | Automated test verifies blank, overlong, invalid-session, and malformed requests return 422 without an AI call or database writes. |
| T-9 Provider failure | PASS | Mocked missing-key/provider failure tests verify safe messages, no detail leakage, saved user input, and a working UI test run. A live deployment was not tested. |
| T-10 UI history restore | PASS | Streamlit AppTest sends a fictional action, starts a second session, selects the first from History, resumes it, and verifies its conversation is shown. |

## Test commands

Run the automated suite from the repository root:

```powershell
python -m unittest discover -s tests -v
```

Run the focused checks for the 2,000-character boundary, database lifecycle, no-match retrieval, UI history restoration, and API validation:

```powershell
python -m unittest tests.test_backend.ReleaseAcceptanceTests tests.test_backend.AIErrorHandlingTests.test_streamlit_history_resumes_the_selected_session tests.test_api.ApiRouteTests.test_invalid_requests_return_unprocessable_entity tests.test_api.ApiRouteTests.test_message_at_maximum_length_is_accepted -v
```

The failed live evaluation cases remain open until they are run with a valid test key against the selected Groq model. Never put the key in this checklist, source files, screenshots, or commits.
