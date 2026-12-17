# Project Game Master

Project Game Master is a browser-based host for fictional, text-based tabletop adventures. It uses Gemini for narration, retrieves facts from two original sample documents, and can create a bounded mission scaffold. The Streamlit app is the player interface; FastAPI reuses the backend for local API testing.

## Requirements

- Python 3.11 or newer
- A Gemini API key for live AI responses
- Internet access for Gemini requests

## Set up locally

Open PowerShell in the project folder and create a virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and replace the `GEMINI_API_KEY` placeholder with your own key. `GEMINI_MODEL` defaults to `gemini-2.5-flash`; change it only if you have a compatible model available. Keep `.env` private: it is ignored by Git. Never put a real key in source files, screenshots, issues, or commits.

To leave the virtual environment, run `deactivate`.

## Check the Gemini connection

With the virtual environment active and `.env` configured, run:

```powershell
python ai.py
```

This sends a small test request. A successful response confirms the connection. Missing-key and provider failures are reported with safe messages; credentials and raw provider details are not printed.

## Run the Streamlit app

In the project folder, with the virtual environment active:

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit. Use **Play** to chat, **History** to review or resume a session, and **About & Rules** to read the storage notice and source-document labels. The app stores sessions, messages, and generated adventures in `game_master.db` beside the project files. Local SQLite data is excluded from Git; do not enter sensitive personal information.

## Run the FastAPI service locally

Open a second PowerShell window, activate the same virtual environment, and run:

```powershell
uvicorn api:app --reload
```

The local API base URL is `http://127.0.0.1:8000`. Check process health:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
```

Send a fictional chat message (a new session is created when `session_id` is omitted):

```powershell
$body = @{ message = "I follow the blue lantern toward the lighthouse." } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8000/chat" -Method Post -ContentType "application/json" -Body $body
```

`POST /chat` returns a `session_id`, an `answer`, and `tool_used` (which is `null` unless the adventure tool was used). Invalid requests return a validation error. `/health` checks that the API process is responsive; it does not check Gemini availability. FastAPI is for local run and testing here; it is **not** hosted by Streamlit Community Cloud.

## Run tests

With the virtual environment active:

```powershell
python -m unittest discover -s tests -v
```

The test suite uses temporary databases and mocked AI responses; it does not require a live Gemini key. The five live/manual AI evaluation cases and their pass/fail fields are in [`tests/test_ai_eval.md`](tests/test_ai_eval.md). Run those separately with a valid test key, and record observed behavior rather than expecting exact generated wording.

## Deploy the Streamlit app

Streamlit Community Cloud hosts the Streamlit interface only. It does not deploy the FastAPI service.

1. Push the project to a GitHub repository without `.env`, database files, or other secrets.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app**, then select the repository, branch, and `app.py` entry point.
3. In **Advanced settings**, choose Python 3.11 or newer and add the following root-level values in the **Secrets** field, replacing the key placeholder there:

   ```toml
   GEMINI_API_KEY = "paste-your-private-key-here"
   GEMINI_MODEL = "gemini-2.5-flash"
   ```

   Configure the real key only in the platform’s private secrets settings. Do not commit it or put it in this README. `app.py` passes these Streamlit secrets to the existing AI configuration; if `GEMINI_API_KEY` is missing, the app shows the existing safe configuration error.
4. Save and wait for the app to finish starting. Open its assigned URL and try a fictional player action. Confirm that the AI responds and that no credentials or provider details appear in any error.
5. Record the assigned public URL here after deployment:

   **Public app URL:** Pending deployment.

The deployed SQLite file may be temporary and can be lost when the app restarts or is redeployed. Do not promise durable cloud history. FastAPI remains a locally run and tested service unless it is separately hosted and documented.

## Screenshots

These screenshots show the current Play and History tabs with fictional Greywake Lighthouse conversation data. They contain no API keys, personal information, or private paths.

### Play

![Play tab showing a fictional lighthouse conversation](docs/screenshots/play.png)

### History

![History tab showing the saved fictional conversation](docs/screenshots/history.png)
