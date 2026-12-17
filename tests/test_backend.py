import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

import ai
import backend
import db
from streamlit.testing.v1 import AppTest
from ai import AIToolError, AIConnectionError, AIResponse, ToolCallRequest
from backend import (
    ALLOWED_DIFFICULTIES,
    ALLOWED_GENRES,
    MISSION_FAILURE_MESSAGE,
    generate_adventure,
)


class GenerateAdventureTests(unittest.TestCase):
    def test_valid_inputs_return_all_required_fields(self):
        for genre in ALLOWED_GENRES:
            for difficulty in ALLOWED_DIFFICULTIES:
                with self.subTest(genre=genre, difficulty=difficulty):
                    adventure = generate_adventure(genre, difficulty, 3)

                    self.assertEqual(
                        set(adventure),
                        {
                            "title",
                            "premise",
                            "objectives",
                            "clues",
                            "challenges",
                            "starting_state",
                        },
                    )
                    self.assertIsInstance(adventure["title"], str)
                    self.assertIsInstance(adventure["premise"], str)
                    self.assertIsInstance(adventure["objectives"], list)
                    self.assertIsInstance(adventure["clues"], list)
                    self.assertIsInstance(adventure["challenges"], list)
                    self.assertTrue(
                        all(
                            isinstance(value, str)
                            for field in ("objectives", "clues", "challenges")
                            for value in adventure[field]
                        )
                    )
                    starting_state = adventure["starting_state"]
                    self.assertEqual(
                        set(starting_state),
                        {"location", "known_facts", "next_choice"},
                    )
                    self.assertIsInstance(starting_state["location"], str)
                    self.assertIsInstance(starting_state["known_facts"], list)
                    self.assertTrue(
                        all(
                            isinstance(fact, str)
                            for fact in starting_state["known_facts"]
                        )
                    )
                    self.assertIsInstance(starting_state["next_choice"], str)
                    json.dumps(adventure)

    def test_party_size_boundaries_are_accepted(self):
        for party_size in range(1, 7):
            with self.subTest(party_size=party_size):
                adventure = generate_adventure("fantasy", "normal", party_size)
                self.assertIn(str(party_size), adventure["premise"])

    def test_invalid_genres_are_rejected(self):
        for genre in ("horror", "", None):
            with self.subTest(genre=genre):
                with self.assertRaises(ValueError):
                    generate_adventure(genre, "normal", 3)

    def test_invalid_difficulties_are_rejected(self):
        for difficulty in ("impossible", "", None):
            with self.subTest(difficulty=difficulty):
                with self.assertRaises(ValueError):
                    generate_adventure("fantasy", difficulty, 3)

    def test_invalid_party_sizes_are_rejected(self):
        for party_size in (0, 7, -1, 1.5, True, "3", None):
            with self.subTest(party_size=party_size):
                with self.assertRaises(ValueError):
                    generate_adventure("fantasy", "normal", party_size)


class AIErrorHandlingTests(unittest.TestCase):
    def test_missing_key_has_the_documented_safe_message(self):
        with patch.object(ai, "load_dotenv"), patch.object(
            ai.os,
            "getenv",
            return_value="",
        ):
            with self.assertRaises(AIConnectionError) as error:
                ai.get_ai_response_with_tool("I inspect the lighthouse.")

        self.assertEqual(
            error.exception.user_message,
            "AI is not configured. Check the API key in your local .env "
            "or deployment secrets.",
        )

    def test_provider_error_does_not_expose_exception_details(self):
        client = MagicMock()
        client.__enter__.return_value = client
        client.chat.completions.create.side_effect = ai.OpenAIError(
            "private header and provider trace"
        )

        with (
            patch.object(ai, "load_dotenv"),
            patch.object(
                ai.os,
                "getenv",
                side_effect=["test-groq-key", ai.DEFAULT_MODEL],
            ),
            patch.object(ai, "OpenAI", return_value=client),
            self.assertRaises(AIConnectionError) as error,
        ):
            ai.get_ai_response_with_tool("I inspect the lighthouse.")

        self.assertEqual(error.exception.category, "unavailable")
        self.assertNotIn("private header", str(error.exception))
        self.assertEqual(
            error.exception.user_message,
            "Could not reach the AI service; your message is saved. Please retry.",
        )

    def test_completion_uses_groq_endpoint_model_and_tool_schema(self):
        client = MagicMock()
        client.__enter__.return_value = client
        tool_schema = {"type": "function", "function": {"name": "sample"}}

        with (
            patch.object(ai, "load_dotenv"),
            patch.object(
                ai.os,
                "getenv",
                side_effect=["test-groq-key", ai.DEFAULT_MODEL],
            ) as get_environment_value,
            patch.object(ai, "OpenAI", return_value=client) as openai_client,
        ):
            ai._create_completion(
                [{"role": "user", "content": "I inspect the lighthouse."}],
                max_tokens=50,
                tools=[tool_schema],
            )

        openai_client.assert_called_once_with(
            api_key="test-groq-key",
            base_url="https://api.groq.com/openai/v1",
            max_retries=0,
            timeout=15.0,
        )
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], "openai/gpt-oss-120b")
        self.assertEqual(request["max_completion_tokens"], 50)
        self.assertNotIn("max_tokens", request)
        self.assertEqual(request["tools"], [tool_schema])
        self.assertEqual(request["tool_choice"], "auto")
        self.assertEqual(
            get_environment_value.call_args_list,
            [
                call("GROQ_API_KEY"),
                call("GROQ_MODEL", ai.DEFAULT_MODEL),
            ],
        )

    def test_streamlit_shows_safe_provider_error_and_keeps_user_message(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "ui_failure.db"
            original_initialize = db.initialize_database
            original_create = db.create_session
            original_list = db.list_sessions
            original_load = db.load_messages
            original_save = db.save_message

            with (
                patch.object(
                    db,
                    "initialize_database",
                    side_effect=lambda *args, **kwargs: original_initialize(
                        database_path
                    ),
                ),
                patch.object(
                    db,
                    "create_session",
                    side_effect=lambda title="New adventure", *args, **kwargs: (
                        original_create(title, database_path)
                    ),
                ),
                patch.object(
                    db,
                    "list_sessions",
                    side_effect=lambda *args, **kwargs: original_list(database_path),
                ),
                patch.object(
                    db,
                    "load_messages",
                    side_effect=lambda session_id, *args, **kwargs: original_load(
                        session_id,
                        database_path,
                    ),
                ),
                patch.object(
                    backend,
                    "save_message",
                    side_effect=lambda session_id, role, content: original_save(
                        session_id,
                        role,
                        content,
                        database_path,
                    ),
                ),
                patch.object(
                    backend,
                    "get_ai_response_with_tool",
                    side_effect=AIConnectionError("private provider trace"),
                ),
            ):
                app_path = Path(__file__).parent.parent / "app.py"
                app_test = AppTest.from_file(str(app_path)).run()
                app_test.text_input[0].set_value("I inspect the lighthouse.")
                next(
                    button
                    for button in app_test.button
                    if button.label == "Send"
                ).click()
                app_test.run()

            self.assertFalse(app_test.exception)
            errors = "\n".join(str(error.value) for error in app_test.error)
            self.assertIn(
                "Could not reach the AI service; your message is saved. Please retry.",
                errors,
            )
            self.assertNotIn("private provider trace", errors)
            messages = original_load(
                app_test.session_state["current_session_id"],
                database_path,
            )
            self.assertEqual(
                [(message["role"], message["content"]) for message in messages],
                [("user", "I inspect the lighthouse.")],
            )

    def test_streamlit_history_resumes_the_selected_session(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "ui_history.db"
            original_initialize = db.initialize_database
            original_create = db.create_session
            original_list = db.list_sessions
            original_load = db.load_messages
            original_save = db.save_message

            with (
                patch.object(
                    db,
                    "initialize_database",
                    side_effect=lambda *args, **kwargs: original_initialize(
                        database_path
                    ),
                ),
                patch.object(
                    db,
                    "create_session",
                    side_effect=lambda title="New adventure", *args, **kwargs: (
                        original_create(title, database_path)
                    ),
                ),
                patch.object(
                    db,
                    "list_sessions",
                    side_effect=lambda *args, **kwargs: original_list(database_path),
                ),
                patch.object(
                    db,
                    "load_messages",
                    side_effect=lambda session_id, *args, **kwargs: original_load(
                        session_id,
                        database_path,
                    ),
                ),
                patch.object(
                    backend,
                    "save_message",
                    side_effect=lambda session_id, role, content: original_save(
                        session_id,
                        role,
                        content,
                        database_path,
                    ),
                ),
                patch.object(
                    backend,
                    "get_ai_response_with_tool",
                    return_value=AIResponse(
                        content="You reach Greywake Lighthouse."
                    ),
                ),
            ):
                app_path = Path(__file__).parent.parent / "app.py"
                app_test = AppTest.from_file(str(app_path)).run()
                app_test.text_input[0].set_value(
                    "I follow the lantern to Greywake Lighthouse."
                )
                next(
                    button
                    for button in app_test.button
                    if button.label == "Send"
                ).click()
                app_test.run()
                first_session_id = app_test.session_state["current_session_id"]

                next(
                    button
                    for button in app_test.button
                    if button.label == "Start a new session"
                ).click()
                app_test.run()
                second_session_id = app_test.session_state["current_session_id"]

                self.assertNotEqual(first_session_id, second_session_id)
                history_selectbox = next(
                    selectbox
                    for selectbox in app_test.selectbox
                    if selectbox.label == "Saved sessions"
                )
                history_selectbox.set_value(first_session_id)
                app_test.run()
                next(
                    button
                    for button in app_test.button
                    if button.label == "Resume this session"
                ).click()
                app_test.run()

            self.assertFalse(app_test.exception)
            self.assertEqual(
                app_test.session_state["current_session_id"],
                first_session_id,
            )
            self.assertTrue(
                any(
                    "I follow the lantern to Greywake Lighthouse."
                    in str(element.value)
                    for element in app_test.markdown
                )
            )
            self.assertTrue(
                any(
                    "You reach Greywake Lighthouse." in str(element.value)
                    for element in app_test.markdown
                )
            )


class AdventureToolFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "tool_test.db"
        db.initialize_database(self.database_path)
        self.session_id = db.create_session(database_path=self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _save_message(self, session_id, role, content):
        return db.save_message(
            session_id,
            role,
            content,
            self.database_path,
        )

    def _save_adventure(self, session_id, adventure):
        return db.save_adventure(
            session_id,
            adventure,
            self.database_path,
        )

    def test_ai_request_declares_only_the_adventure_tool(self):
        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="generate_adventure",
                arguments='{"genre":"fantasy","difficulty":"easy","party_size":3}',
            ),
        )
        response_message = SimpleNamespace(content=None, tool_calls=[tool_call])
        completion = SimpleNamespace(
            choices=[SimpleNamespace(message=response_message)]
        )

        with patch.object(ai, "_create_completion", return_value=completion) as request:
            response = ai.get_ai_response_with_tool("Generate a mission.")

        self.assertEqual(
            request.call_args.kwargs["tools"],
            [ai.ADVENTURE_TOOL_SCHEMA],
        )
        self.assertEqual(
            ai.ADVENTURE_TOOL_SCHEMA["function"]["name"],
            "generate_adventure",
        )
        parameters = ai.ADVENTURE_TOOL_SCHEMA["function"]["parameters"]
        self.assertEqual(
            parameters["required"],
            ["genre", "difficulty", "party_size"],
        )
        self.assertFalse(parameters["additionalProperties"])
        self.assertEqual(parameters["properties"]["party_size"]["minimum"], 1)
        self.assertEqual(parameters["properties"]["party_size"]["maximum"], 6)
        self.assertEqual(response.tool_call.name, "generate_adventure")

    def test_multiple_tool_calls_are_rejected(self):
        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(name="generate_adventure", arguments="{}"),
        )
        response_message = SimpleNamespace(
            content=None,
            tool_calls=[tool_call, tool_call],
        )
        completion = SimpleNamespace(
            choices=[SimpleNamespace(message=response_message)]
        )

        with (
            patch.object(ai, "_create_completion", return_value=completion),
            self.assertRaises(AIToolError),
        ):
            ai.get_ai_response_with_tool("Generate a mission.")

    def test_tool_result_is_returned_to_model(self):
        completion = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="The mission begins at the forest tower."
                    )
                )
            ]
        )
        tool_call = ToolCallRequest(
            call_id="call-2",
            name="generate_adventure",
            arguments='{"genre":"fantasy","difficulty":"easy","party_size":3}',
            assistant_content=None,
        )
        mission = generate_adventure("fantasy", "easy", 3)

        with patch.object(ai, "_create_completion", return_value=completion) as request:
            answer = ai.get_ai_response_after_tool(
                "Generate a mission.",
                tool_call,
                mission,
            )

        messages = request.call_args.args[0]
        self.assertEqual(messages[-1]["role"], "tool")
        self.assertEqual(messages[-1]["tool_call_id"], "call-2")
        self.assertEqual(json.loads(messages[-1]["content"]), mission)
        self.assertEqual(answer, "The mission begins at the forest tower.")

    def test_selected_tool_is_narrated_and_saved(self):
        tool_call = ToolCallRequest(
            call_id="call-3",
            name="generate_adventure",
            arguments='{"genre":"fantasy","difficulty":"easy","party_size":3}',
            assistant_content=None,
        )
        model_response = AIResponse(tool_call=tool_call)
        continued_results = []

        def finish_tool_turn(message, returned_call, result):
            self.assertEqual(returned_call, tool_call)
            continued_results.append(result)
            return json.dumps(result)

        with (
            patch.object(
                backend,
                "get_ai_response_with_tool",
                return_value=model_response,
            ),
            patch.object(
                backend,
                "get_ai_response_after_tool",
                side_effect=finish_tool_turn,
            ),
            patch.object(backend, "save_message", side_effect=self._save_message),
            patch.object(backend, "save_adventure", side_effect=self._save_adventure),
        ):
            reply = backend.chat(
                "Generate an easy fantasy mission for a party of three.",
                self.session_id,
            )

        mission = json.loads(reply)
        self.assertEqual(mission, continued_results[0])
        self.assertEqual(
            set(mission),
            {
                "title",
                "premise",
                "objectives",
                "clues",
                "challenges",
                "starting_state",
            },
        )

        connection = db.get_connection(self.database_path)
        try:
            row = connection.execute(
                """
                SELECT title, premise, objectives_json, clues_json,
                       challenges_json, starting_state_json
                FROM adventures
                WHERE session_id = ?
                """,
                (self.session_id,),
            ).fetchone()
        finally:
            connection.close()

        self.assertIsNotNone(row)
        self.assertEqual(row[0], mission["title"])
        self.assertEqual(json.loads(row[2]), mission["objectives"])
        self.assertEqual(json.loads(row[3]), mission["clues"])
        self.assertEqual(json.loads(row[4]), mission["challenges"])
        self.assertEqual(json.loads(row[5]), mission["starting_state"])

    def test_normal_action_does_not_run_or_save_adventure(self):
        with (
            patch.object(
                backend,
                "get_ai_response_with_tool",
                return_value=AIResponse(content="You reach the old forest path."),
            ),
            patch.object(backend, "get_ai_response_after_tool") as follow_up,
            patch.object(backend, "generate_adventure") as generate,
            patch.object(backend, "save_message", side_effect=self._save_message),
            patch.object(backend, "save_adventure") as save,
        ):
            reply = backend.chat("I walk toward the forest tower.", self.session_id)

        self.assertEqual(reply, "You reach the old forest path.")
        generate.assert_not_called()
        follow_up.assert_not_called()
        save.assert_not_called()

    def test_invalid_tool_requests_are_rejected_without_saving(self):
        invalid_calls = (
            ToolCallRequest("call-4", "unknown_tool", "{}", None),
            ToolCallRequest(
                "call-4b",
                "generate_adventure",
                "not-json",
                None,
            ),
            ToolCallRequest(
                "call-5",
                "generate_adventure",
                '{"genre":"fantasy","difficulty":"easy","party_size":3,"extra":1}',
                None,
            ),
            ToolCallRequest(
                "call-5b",
                "generate_adventure",
                '{"genre":"unsupported","difficulty":"easy","party_size":3}',
                None,
            ),
            ToolCallRequest(
                "call-6",
                "generate_adventure",
                '{"genre":"fantasy","difficulty":"easy","party_size":7}',
                None,
            ),
        )

        for tool_call in invalid_calls:
            with self.subTest(tool_call=tool_call):
                with (
                    patch.object(
                        backend,
                        "get_ai_response_with_tool",
                        return_value=AIResponse(tool_call=tool_call),
                    ),
                    patch.object(
                        backend,
                        "get_ai_response_after_tool",
                    ) as follow_up,
                    patch.object(backend, "save_message", side_effect=self._save_message),
                    patch.object(backend, "save_adventure") as save,
                ):
                    reply = backend.chat("Generate a mission.", self.session_id)

                self.assertEqual(reply, MISSION_FAILURE_MESSAGE)
                follow_up.assert_not_called()
                save.assert_not_called()

        connection = db.get_connection(self.database_path)
        try:
            count = connection.execute(
                "SELECT COUNT(*) FROM adventures WHERE session_id = ?",
                (self.session_id,),
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(count, 0)


class ReleaseAcceptanceTests(unittest.TestCase):
    def test_message_length_is_enforced_by_shared_backend(self):
        with self.assertRaises(ValueError):
            backend._validate_player_message("x" * 2001)
        self.assertEqual(
            backend._validate_player_message("x" * 2000),
            "x" * 2000,
        )

    def test_database_session_and_messages_survive_reopening(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "lifecycle.db"
            db.initialize_database(database_path)
            session_id = db.create_session(database_path=database_path)
            db.save_message(
                session_id,
                "user",
                "I inspect the lighthouse.",
                database_path,
            )
            db.save_message(
                session_id,
                "assistant",
                "You find a brass disc.",
                database_path,
            )

            connection = db.get_connection(database_path)
            try:
                self.assertEqual(
                    connection.execute("PRAGMA foreign_keys").fetchone()[0],
                    1,
                )
            finally:
                connection.close()

            messages = db.load_messages(session_id, database_path)
            self.assertEqual(
                [(message["role"], message["content"]) for message in messages],
                [
                    ("user", "I inspect the lighthouse."),
                    ("assistant", "You find a brass disc."),
                ],
            )

    def test_no_match_retrieval_adds_no_evidence_and_instructs_caution(self):
        query = "xylophonic antimatter"

        self.assertEqual(backend.retrieve_relevant_chunks(query), [])
        prompt = backend._build_ai_message(query, [])

        self.assertIn("No relevant passage was found", prompt)
        self.assertIn("say the documents do not specify it", prompt)
        self.assertNotIn("[Source:", prompt)


if __name__ == "__main__":
    unittest.main()
