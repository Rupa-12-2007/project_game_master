import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import backend
import db
from ai import AIConnectionError, AIResponse, ToolCallRequest
from api import app
from backend import MISSION_FAILURE_MESSAGE


class ApiRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "api_test.db"
        db.initialize_database(self.database_path)
        self.client = TestClient(app)
        self.patchers = (
            patch.object(
                backend,
                "initialize_database",
                side_effect=lambda: db.initialize_database(self.database_path),
            ),
            patch.object(
                backend,
                "create_session",
                side_effect=lambda: db.create_session(
                    database_path=self.database_path
                ),
            ),
            patch.object(
                backend,
                "list_sessions",
                side_effect=lambda: db.list_sessions(self.database_path),
            ),
            patch.object(
                backend,
                "save_message",
                side_effect=self._save_message,
            ),
            patch.object(
                backend,
                "save_adventure",
                side_effect=self._save_adventure,
            ),
        )
        for patcher in self.patchers:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.client.close()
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

    def test_health_returns_ok(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_chat_creates_session_and_saves_answer(self):
        with patch.object(
            backend,
            "get_ai_response_with_tool",
            return_value=AIResponse(content="The observatory door is ajar."),
        ):
            response = self.client.post(
                "/chat",
                json={"message": "I inspect the old observatory."},
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(
            set(result),
            {"session_id", "answer", "tool_used"},
        )
        self.assertEqual(result["answer"], "The observatory door is ajar.")
        self.assertIsNone(result["tool_used"])

        messages = db.load_messages(result["session_id"], self.database_path)
        self.assertEqual(
            [(message["role"], message["content"]) for message in messages],
            [
                ("user", "I inspect the old observatory."),
                ("assistant", "The observatory door is ajar."),
            ],
        )

    def test_chat_reuses_existing_session(self):
        session_id = db.create_session(database_path=self.database_path)
        with patch.object(
            backend,
            "get_ai_response_with_tool",
            return_value=AIResponse(content="A quiet wind passes."),
        ):
            response = self.client.post(
                "/chat",
                json={
                    "message": "I listen at the gate.",
                    "session_id": session_id,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["session_id"], session_id)

    def test_chat_reports_tool_used_when_mission_is_saved(self):
        tool_call = ToolCallRequest(
            call_id="api-tool-1",
            name="generate_adventure",
            arguments='{"genre":"fantasy","difficulty":"easy","party_size":3}',
            assistant_content=None,
        )
        with (
            patch.object(
                backend,
                "get_ai_response_with_tool",
                return_value=AIResponse(tool_call=tool_call),
            ),
            patch.object(
                backend,
                "get_ai_response_after_tool",
                return_value="The Ember Bell of Fernhollow begins to glow.",
            ),
        ):
            response = self.client.post(
                "/chat",
                json={"message": "Generate an easy fantasy mission for three."},
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["tool_used"], "generate_adventure")
        connection = db.get_connection(self.database_path)
        try:
            count = connection.execute(
                "SELECT COUNT(*) FROM adventures WHERE session_id = ?",
                (result["session_id"],),
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(count, 1)

    def test_tool_failure_returns_safe_answer_without_claiming_success(self):
        tool_call = ToolCallRequest(
            call_id="api-tool-invalid",
            name="unknown_tool",
            arguments="{}",
            assistant_content=None,
        )
        with patch.object(
            backend,
            "get_ai_response_with_tool",
            return_value=AIResponse(tool_call=tool_call),
        ):
            response = self.client.post(
                "/chat",
                json={"message": "Generate an adventure."},
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["answer"], MISSION_FAILURE_MESSAGE)
        self.assertIsNone(result["tool_used"])
        self.assertNotIn("unknown_tool", response.text)

        connection = db.get_connection(self.database_path)
        try:
            count = connection.execute(
                "SELECT COUNT(*) FROM adventures WHERE session_id = ?",
                (result["session_id"],),
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(count, 0)

    def test_unknown_session_returns_not_found(self):
        with patch.object(
            backend,
            "get_ai_response_with_tool",
        ) as ai_request:
            response = self.client.post(
                "/chat",
                json={"message": "Continue.", "session_id": 999},
            )

        self.assertEqual(response.status_code, 404)
        ai_request.assert_not_called()

    def test_invalid_requests_return_unprocessable_entity(self):
        invalid_requests = (
            {"message": ""},
            {"message": "   "},
            {"message": "x" * 2001},
            {"message": "I look around.", "session_id": 0},
            {"message": "I look around.", "session_id": True},
            {"message": "I look around.", "session_id": "1"},
            {},
        )

        with patch.object(backend, "get_ai_response_with_tool") as ai_request:
            for payload in invalid_requests:
                with self.subTest(payload=payload):
                    response = self.client.post("/chat", json=payload)
                    self.assertEqual(response.status_code, 422)

        ai_request.assert_not_called()
        connection = db.get_connection(self.database_path)
        try:
            session_count = connection.execute(
                "SELECT COUNT(*) FROM sessions"
            ).fetchone()[0]
            message_count = connection.execute(
                "SELECT COUNT(*) FROM messages"
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(session_count, 0)
        self.assertEqual(message_count, 0)

    def test_message_at_maximum_length_is_accepted(self):
        with patch.object(
            backend,
            "get_ai_response_with_tool",
            return_value=AIResponse(content="The lantern glows."),
        ):
            response = self.client.post(
                "/chat",
                json={"message": "x" * 2000},
            )

        self.assertEqual(response.status_code, 200)
        messages = db.load_messages(
            response.json()["session_id"],
            self.database_path,
        )
        self.assertEqual(len(messages[0]["content"]), 2000)

    def test_ai_failure_returns_safe_service_unavailable_response(self):
        with patch.object(
            backend,
            "get_ai_response_with_tool",
            side_effect=AIConnectionError("provider internals and credentials"),
        ):
            response = self.client.post(
                "/chat",
                json={"message": "I inspect the old observatory."},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"detail": "AI service is unavailable; retry shortly."},
        )
        self.assertNotIn("credentials", response.text)


if __name__ == "__main__":
    unittest.main()
