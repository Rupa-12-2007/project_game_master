# Team Code Walkthrough Map

Each member explains a distinct part of the existing app. For your section, describe what comes in, what it produces, and how one failure is handled.

## M Thoheer — Testing

**Code area:** [`tests/test_api.py`](../tests/test_api.py) and [`tests/test_backend.py`](../tests/test_backend.py).

- **Inputs:** Test messages, API request bodies, mocked AI results, and temporary SQLite databases.
- **Outputs:** Assertions for API responses, saved messages, generated adventures, UI history, and safe errors.
- **Failure case:** A blank or oversized API message is rejected with HTTP 422 before an AI request or database write.

## C chandu — Prompt and AI

**Code area:** [`ai.py`](../ai.py), especially `SYSTEM_PROMPT`, `ADVENTURE_TOOL_SCHEMA`, and `_create_completion`.

- **Inputs:** A player message, retrieved context from the backend, deployment or local AI settings, and the optional adventure tool schema.
- **Outputs:** Narration text or a structured `ToolCallRequest`; `AIConnectionError` carries a safe player-facing message.
- **Failure case:** If `GROQ_API_KEY` is missing, the request stops with the configuration message instead of sending a provider request or exposing a key.

## K Kiran — UI and documentation

**Code area:** [`app.py`](../app.py) and [`README.md`](../README.md).

- **Inputs:** Player text, session/history selections, and Streamlit deployment secrets.
- **Outputs:** Play, History, and About & Rules tabs; visible answers, saved conversations, and setup guidance.
- **Failure case:** If the AI provider is unavailable, the UI shows a safe retry message and remains usable.

## K Rupa — Backend and API

**Code area:** [`backend.py`](../backend.py) and [`api.py`](../api.py).

- **Inputs:** A validated player message, optional session ID, and any model-requested adventure-tool arguments.
- **Outputs:** Retrieved context, a coordinated AI/tool response, persisted chat through the database module, or the API JSON response.
- **Failure case:** An invalid tool name or argument is rejected; the player receives a controlled mission-failure message rather than a traceback.

## K Pallavi — Database

**Code area:** [`db.py`](../db.py), including `get_connection`, `create_session`, `save_message`, `load_messages`, and `save_adventure`.

- **Inputs:** Session IDs, message roles and text, and structured adventure fields.
- **Outputs:** SQLite rows for sessions, messages, and adventures; message history is returned in chronological order.
- **Failure case:** A message for a nonexistent session violates the foreign key and raises a SQLite error; the UI/API handles database errors with a safe message.

## Timed demo — under five minutes

### Before the timer

- Confirm the deployed Streamlit URL is recorded under **Public app URL** in [`README.md`](../README.md), open it, and confirm the Play, History, and About & Rules tabs load. The README currently says **Pending deployment**; do not describe a local app as the public deployment. If the URL is still pending, finish deployment before presenting this as a public-app demo.
- In a second terminal, activate the project virtual environment and start the local API with `uvicorn api:app --reload`. FastAPI is local-only; it is not part of the Streamlit public deployment.
- Configure any Groq key only in the platform's private secrets or local `.env`. Never display or paste the key during the demo.

| Time | Demo step and input | Expected visible result | Fallback |
|---|---|---|---|
| 0:00–0:20 | Open the public URL and select **Play**. | Project Game Master loads and shows a current session and message box. | If the public URL is unavailable or still pending, stop and report that deployment is not ready; do not substitute a local URL and call it public. |
| 0:20–0:55 | Ask: “According to the sample rules, how many supply tokens does a new explorer start with?” | The answer is **3 supply tokens** and names `game_rules.md` or “Starting Supplies.” | If the provider fails, show the safe retry/configuration message. Do not display secrets; continue with the non-AI API health check. |
| 0:55–1:25 | Send: “I follow the blue lantern toward the lighthouse.” | A fictional in-world response appears after the player action in the conversation. | If the provider fails, point out that the UI reports a safe error and the player message is saved; retry only if time permits. |
| 1:25–2:10 | Request: “Generate an easy fantasy mission for a party of three.” | A mission appears with a title, premise, objectives, clues, challenges, and starting state. The backend uses `generate_adventure`, and the result is saved. | If the provider is unavailable or the tool fails, show the safe error. Do not claim a mission was generated; move on to History and the API health check. |
| 2:10–2:40 | Open **History**, select the current session, and review it. | The fictional action and any generated mission are visible in the saved session. | If cloud SQLite history has reset, explain that deployed storage may be ephemeral; do not claim permanent retention. |
| 2:40–3:00 | Switch to the terminal running local FastAPI and check health: `Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"` | The response is `status: ok`, showing the local API process is responsive. | If it does not respond, start `uvicorn api:app --reload` from the project folder and retry. This check does not require Groq. |
| 3:00–4:20 | Send one fictional API chat message in PowerShell: `$body = ConvertTo-Json -InputObject @{ message = "I inspect the brass disc beside the lighthouse stairs." }` then `Invoke-RestMethod -Uri "http://127.0.0.1:8000/chat" -Method Post -ContentType "application/json" -Body $body` | The response includes `session_id`, an AI `answer`, and `tool_used` (normally `null` for this action). | If Groq is unavailable, the endpoint returns the safe HTTP 503 detail. Show that `/health` can still return `status: ok`; never show credentials or raw provider details. |
| 4:20–4:40 | Close by naming the app/API boundary and the SQLite persistence limitation. | Teammates can identify the public Streamlit UI, local API, and potentially ephemeral deployed history. | If time is short, skip discussion; do not skip or misrepresent an expected result. |
