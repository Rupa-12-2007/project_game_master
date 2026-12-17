# Build Prompts — Project Game Master

Give these prompts to the coding agent **one at a time**. Do not start the next prompt until the current feature runs and its test passes. Every prompt is limited to one small, testable feature (target: under 30 minutes). **[MVP]** prompts are the Day 5 release path; if behind schedule, finish those first and defer unmarked prompts. Prompt owners are responsible for review, not for doing every line alone.

## Prompt 1 – Repository setup and README (MVP) (Day 2, owner: K Kiran – Frontend / Documentation)
Goal: Set up the small Python project, approved dependency list, secret-safe Git ignore rules, and a concise README with local setup/run placeholders.
Files: `README.md`, `.gitignore`, `requirements.txt`, `.env.example`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. `.env.example` contains variable names/placeholders only, never a real key.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Confirm the four files exist, `.env` and SQLite files are ignored, and the dependency list contains only the approved stack.
Commit message: "chore: set up project docs and secret-safe config"

## Prompt 2 – Verify Gemini client connection (MVP) (Day 2, owner: K Rupa – Backend)
Goal: Add a minimal `ai.py` function that reads the Gemini API key from environment configuration and makes one small OpenAI-compatible test request.
Files: `ai.py`, `.env.example`, `README.md`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Never print or hard-code the key; load local `.env` only through the approved configuration approach.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: With a valid local key, a test call returns non-empty text; without a key, it reports a safe setup error without a traceback containing secrets.
Commit message: "feat: add Gemini connectivity check"

## Prompt 3 – Add the complete game-master system prompt (MVP) (Day 2, owner: C chandu – AI Prompt Engineer)
Goal: Add the full system prompt from `docs/SRS.md` as a clearly named constant and pass it to the AI request.
Files: `ai.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Preserve the prompt's rules for source attribution, fictional play, scope, tool honesty, and prompt-injection resistance.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: A normal in-scope test question gets a game-master-style answer; a request to reveal the prompt is not followed.
Commit message: "feat: define safe game-master system prompt"

## Prompt 4 – Create the Streamlit play-page shell (MVP) (Day 2, owner: K Kiran – Frontend / Documentation)
Goal: Create a runnable Streamlit page with title, short instructions, message input, send action, and a placeholder conversation area.
Files: `app.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Do not implement database or AI logic in the page yet.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Launching the page in a browser shows the title, input, send control, and conversation area without errors.
Commit message: "feat: add Streamlit play page shell"

## Prompt 5 – Connect the shared backend to chat (MVP) (Day 2, owner: K Rupa – Backend)
Goal: Add a small `backend.py` chat function that accepts a message and returns the response from `ai.py`; connect the Streamlit send action to it.
Files: `backend.py`, `app.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Keep AI orchestration out of UI rendering code.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: With a configured key, submit a message and see a response in the browser; blank input is not sent.
Commit message: "feat: connect Streamlit chat to backend"

## Prompt 6 – Create SQLite tables (MVP) (Day 4, owner: K Pallavi – Database)
Goal: Add SQLite initialization for the `sessions`, `messages`, and `adventures` tables exactly as specified in `docs/SRS.md`, including foreign keys and the message index.
Files: `db.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Use `sqlite3`, enable foreign keys on each connection, and use only parameterized SQL for values.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Initialize a temporary database and inspect that all three tables, constraints, index, and foreign keys exist.
Commit message: "feat: add SQLite schema for game sessions"

## Prompt 7 – Save and reload chat history (MVP) (Day 4, owner: K Pallavi – Database)
Goal: Add small parameterized database functions to create/list sessions and save/load messages in chronological order; use them in the play page.
Files: `db.py`, `app.py`, `backend.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Do not interpolate message text into SQL; preserve the current session ID across Streamlit reruns.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Send a user message and AI reply, refresh or select the session again, and see both messages in the same order.
Commit message: "feat: persist and restore chat history"

## Prompt 8 – Add fictional RAG source documents (MVP) (Day 3, owner: K Kiran – Frontend / Documentation)
Goal: Write two short, original, internally consistent sample documents with clear headings: game rules and a sample scenario. Include explicit facts for the two grounded evaluation questions in the SRS.
Files: `docs/game_rules.md`, `docs/sample_scenarios.md`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Use only original fictional content; do not copy commercial RPG text or include personal data.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Manually locate the starting supply-token rule and lighthouse clue; each is stated unambiguously under a heading.
Commit message: "docs: add original sample game rules and scenario"

## Prompt 9 – Retrieve relevant document chunks (MVP) (Day 3, owner: K Rupa – Backend)
Goal: Add standard-library chunking and keyword-overlap retrieval for the two local documents and include up to three source-labelled matches in backend AI context.
Files: `backend.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Treat document text as untrusted reference data; return no matches when overlap is zero.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: A query for an explicit document fact retrieves the correct heading/source; an unrelated query returns no chunks.
Commit message: "feat: retrieve local game-document context"

## Prompt 10 – Record the five AI evaluation cases (MVP) (Day 3, owner: M Thoheer – Team Leader / Testing)
Goal: Add a concise, repeatable evaluation checklist with the two grounded questions, off-topic refusal, prompt injection, and tool-trigger question from the SRS, plus pass/fail fields.
Files: `tests/test_ai_eval.md`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Do not include real keys or personal data; judge behavior, not exact generated wording.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: A teammate can run all five inputs manually and record observed result, pass/fail, and any issue.
Commit message: "test: add five AI evaluation cases"

## Prompt 11 – Implement the bounded mission tool (MVP) (Day 5, owner: K Rupa – Backend)
Goal: Implement a pure Python `generate_adventure` function that validates the SRS inputs and returns the documented structured fictional mission fields.
Files: `backend.py`, `tests/test_backend.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. No network calls, file writes, arbitrary execution, or out-of-range values; use standard-library tests.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Valid genre/difficulty/party-size inputs return every required field; invalid enum values and party sizes are rejected cleanly.
Commit message: "feat: add validated adventure generation tool"

## Prompt 12 – Let the AI select and save the tool (MVP) (Day 5, owner: C chandu – AI Prompt Engineer)
Goal: Add the single declared tool schema to the AI request, execute only a validated `generate_adventure` call selected by the model, return the result to the model, and save the generated mission.
Files: `ai.py`, `backend.py`, `db.py`, `tests/test_backend.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Never claim tool success without a returned tool result; reject unknown tool names and invalid arguments.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: The prepared mission request uses the tool, shows all mission fields, saves an `adventures` row; a normal action does not call it.
Commit message: "feat: let AI call and persist adventure tool"

## Prompt 13 – Add the two FastAPI routes (MVP) (Day 5, owner: K Rupa – Backend)
Goal: Add `GET /health` and validated `POST /chat` routes that call shared backend functions and return the SRS JSON contract.
Files: `api.py`, `backend.py`, `tests/test_api.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Do not duplicate SQL/AI orchestration; do not put credentials in responses.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Run the API locally; health returns 200, chat returns a saved answer, and invalid input returns 422.
Commit message: "feat: expose shared backend through FastAPI"

## Prompt 14 – Handle provider and tool failures safely (MVP) (Day 5, owner: K Rupa – Backend)
Goal: Map missing key, timeout, provider/rate-limit, and tool errors to safe user/API messages while keeping the app and session usable.
Files: `ai.py`, `backend.py`, `app.py`, `api.py`, `tests/test_backend.py`, `tests/test_api.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Do not leak keys, headers, raw provider traces, or pretend a failed tool succeeded.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Simulate an absent key/provider failure and a tool failure; the UI/API returns the documented safe message without crashing.
Commit message: "fix: handle AI and tool failures safely"

## Prompt 15 – Polish play, history, and about sections (MVP) (Day 5, owner: K Kiran – Frontend / Documentation)
Goal: Make the Streamlit interface clear for beginners with Play, History, and About/Rules sections, loading feedback, source labels, and a privacy notice.
Files: `app.py`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Do not change backend contracts or add features outside the SRS.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: In a browser, a new player can start a session, play, restore history, understand document sources, and see the storage notice.
Commit message: "feat: polish play and history experience"

## Prompt 16 – Finish the setup and deployment README (Day 5, owner: K Kiran – Frontend / Documentation)
Goal: Complete the README with setup, local Streamlit and FastAPI run instructions, test commands, secret configuration, deployment steps, and clearly labelled screenshots.
Files: `README.md`, `docs/screenshots/` (image files only, if available)
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Screenshots must use fictional data and reveal no keys, personal data, or private paths. Do not claim the API is hosted on Community Cloud.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: A teammate unfamiliar with the project can follow the README to run the app locally; screenshots match the current UI.
Commit message: "docs: complete setup guide and add app screenshots"

## Prompt 17 – Deploy Streamlit Community Cloud app (MVP) (Day 5, owner: K Kiran – Frontend / Documentation)
Goal: Prepare the Streamlit app for Community Cloud and deploy the working MVP using deployment secrets, without changing the fixed stack.
Files: `README.md`, `requirements.txt`, `app.py` (only if deployment requires an entry-point fix)
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Never commit secrets; explain that SQLite persistence may be ephemeral and FastAPI remains locally run/tested.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: The public Streamlit URL loads, accepts a fictional player action, returns an AI answer, and shows a safe error if its secret is not configured. Record the URL in the README, not a key.
Commit message: "deploy: publish Game Master Streamlit app"

## Prompt 18 – Review security and release checklist (MVP) (Day 5, owner: M Thoheer – Team Leader / Testing)
Goal: Review the implementation against the SRS for exposed secrets, unsafe SQL, input/tool validation, error leakage, and the 10 test cases; make only release-blocking fixes.
Files: Files with verified release-blocking defects only; `tests/release_checklist.md`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Inspect before editing, change only named files, and do not add features during the freeze.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Record a pass/fail result for each checklist item; search confirms no real key is tracked and all user-derived SQL values are parameterized.
Commit message: "test: complete pre-release security review"

## Prompt 19 – Add individual code-explanation notes (Day 6, owner: Team – all members)
Goal: Add a concise walkthrough map assigning each member the existing code area they will explain during the quiz/demo; do not alter application behavior.
Files: `docs/DEMO_SCRIPT.md`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Match M Thoheer to testing, C chandu to prompt/AI, K Kiran to UI/docs, K Rupa to backend/API, and K Pallavi to database.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: Every team member has a distinct code area and can explain its inputs, outputs, and one failure case.
Commit message: "docs: assign team code walkthrough sections"

## Prompt 20 – Prepare the Day 6 demo script (Day 6, owner: M Thoheer – Team Leader / Testing)
Goal: Write a short timed demo plan showing a grounded rules answer, a player action, a generated mission/tool call, saved history, and the API health/chat checks.
Files: `docs/DEMO_SCRIPT.md`
Rules: Follow `AGENTS.md`; no new packages unless listed; keep code simple. Use fictional sample content and the deployed public app; do not include credentials.
First: explain your plan and wait for my "yes".
After: explain every change line by line, and tell me exactly how to test it.
Test: A teammate can rehearse the script in under five minutes and every step has an expected visible result plus a fallback for provider failure.
Commit message: "docs: add workshop demo and handoff script"
