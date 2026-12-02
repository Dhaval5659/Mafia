"""
Automated Test Suite for Party & Mafia Game Manager.

Tests:
1. Database layer: SQLite schema (ZERO secret/role columns), add, toggle, duplicate check, delete, clear.
2. Mafia module & discreet mobile-safe emails (16px role text, no colored background box, fellow mafia list).
3. Spyfall module: validation, assignment, zero-leak spy email, location email, reveal.
4. Undercover module: validation, assignment, zero-leak undercover email (never told they're undercover), Mr. White, reveal.
5. Flask API & Strict Privacy:
   - /api/games returns Mafia, Spyfall, Undercover.
   - Mafia start/status/retry NEVER expose roles, and /api/game/reveal is BLOCKED (400) for Mafia.
   - Spyfall/Undercover withhold secrets until POST /api/game/reveal is explicitly called.
   - Retry failed emails updates status without leaking secrets.
   - New Game wipes memory while preserving SQLite players.
   - Dashboard HTML includes theme toggle (Dark/White) and 100s discussion timer.
"""

import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import database as db
import games
import mailer
from app import active_game, app
from games import mafia, spyfall, undercover


class TestDatabaseLayer(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_file.close()
        self.db_path = self.temp_file.name
        db.init_db(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except OSError:
                pass

    def test_schema_has_no_role_columns(self):
        """CRITICAL PRIVACY TEST: Ensure the SQLite database schema has ZERO role/secret columns."""
        with db.get_db_connection(self.db_path) as conn:
            columns = [row["name"] for row in conn.execute("PRAGMA table_info(players)").fetchall()]
            expected_fields = {"id", "name", "email", "in_game", "created_at"}
            self.assertEqual(set(columns), expected_fields)
            for col in columns:
                self.assertNotIn("role", col.lower())
                self.assertNotIn("secret", col.lower())
                self.assertNotIn("mafia", col.lower())
                self.assertNotIn("word", col.lower())

    def test_add_toggle_delete_clear_players(self):
        p1 = db.add_player("Alice", "alice@example.com", in_game=True, db_path=self.db_path)
        db.add_player("Bob", "bob@example.com", in_game=False, db_path=self.db_path)

        self.assertEqual(len(db.get_all_players(self.db_path)), 2)
        self.assertEqual(len(db.get_active_players(self.db_path)), 1)

        updated = db.toggle_player_status(p1["id"], False, db_path=self.db_path)
        self.assertFalse(updated["in_game"])
        self.assertEqual(len(db.get_active_players(self.db_path)), 0)

        self.assertTrue(db.delete_player(p1["id"], db_path=self.db_path))
        self.assertEqual(len(db.get_all_players(self.db_path)), 1)

        db.clear_all_players(db_path=self.db_path)
        self.assertEqual(len(db.get_all_players(self.db_path)), 0)

    def test_duplicate_and_invalid_email_rejected(self):
        db.add_player("Alice", "alice@example.com", in_game=True, db_path=self.db_path)
        with self.assertRaises(ValueError):
            db.add_player("Alice Two", "ALICE@EXAMPLE.COM", in_game=True, db_path=self.db_path)
        with self.assertRaises(ValueError):
            db.add_player("Bad", "notanemail", in_game=True, db_path=self.db_path)


class TestMafiaMailerAndGame(unittest.TestCase):
    def test_discreet_mobile_safe_email(self):
        """Mafia email must keep compact 16px text and NO colored background badge."""
        msg = mailer.create_role_email(
            sender_email="host@gmail.com",
            recipient_name="Alice",
            recipient_email="alice@example.com",
            role="Doctor",
        )
        self.assertEqual(msg["Subject"], "Your Mafia Game Role")

        text_part = msg.get_payload(0).get_payload(decode=True).decode("utf-8")
        self.assertIn("Hello Alice", text_part)
        self.assertIn("YOUR SECRET ROLE: DOCTOR", text_part)
        self.assertIn("Keep your role secret!", text_part)

        html_part = msg.get_payload(1).get_payload(decode=True).decode("utf-8")
        self.assertIn("font-size: 16px", html_part)
        self.assertNotIn("font-size: 30px", html_part)
        self.assertNotIn("#d97706", html_part)
        self.assertNotIn("#16a34a", html_part)
        self.assertIn("Keep your role secret!", html_part)

    def test_mafia_knowledge_inclusion(self):
        msg = mailer.create_role_email(
            sender_email="host@gmail.com",
            recipient_name="Alice",
            recipient_email="alice@example.com",
            role="Mafia",
            fellow_mafia=["Bob", "Charlie"],
        )
        text_part = msg.get_payload(0).get_payload(decode=True).decode("utf-8")
        self.assertIn("Fellow Mafia member(s): Bob, Charlie", text_part)


class TestSpyfallAndUndercoverModules(unittest.TestCase):
    def setUp(self):
        self.players = [
            {"id": i, "name": f"Player {i}", "email": f"p{i}@example.com", "in_game": True}
            for i in range(1, 6)
        ]

    def test_spyfall_validation_assign_and_reveal(self):
        self.assertTrue(len(spyfall.validate({"num_spies": 1}, self.players[:3])) > 0)
        self.assertTrue(len(spyfall.validate({"num_spies": 3}, self.players)) > 0)
        self.assertEqual(len(spyfall.validate({"num_spies": 1}, self.players)), 0)

        assignments = spyfall.assign({"num_spies": 1, "give_roles": True}, self.players)
        spies = [a for a in assignments if a["is_spy"]]
        non_spies = [a for a in assignments if not a["is_spy"]]
        self.assertEqual(len(spies), 1)
        self.assertEqual(len(non_spies), 4)

        location = assignments[0]["location"]
        spy_sub, spy_body = spyfall.build_email(spies[0])
        self.assertEqual(spy_sub, "Your Secret for Spyfall")
        self.assertNotIn(location.lower(), spy_body.lower())

        reveal = spyfall.get_reveal(assignments)
        self.assertEqual(reveal["secret_answer"], location)
        self.assertEqual(len(reveal["spies"]), 1)

    def test_undercover_validation_assign_and_reveal(self):
        self.assertEqual(len(undercover.validate({"num_undercover": 1, "mr_white": True}, self.players)), 0)
        assignments = undercover.assign({"num_undercover": 1, "mr_white": True}, self.players)

        civilians = [a for a in assignments if a["role_type"] == "civilian"]
        undercovers = [a for a in assignments if a["role_type"] == "undercover"]
        mr_whites = [a for a in assignments if a["role_type"] == "mr_white"]
        self.assertEqual(len(civilians), 3)
        self.assertEqual(len(undercovers), 1)
        self.assertEqual(len(mr_whites), 1)

        unc_sub, unc_body = undercover.build_email(undercovers[0])
        self.assertEqual(unc_sub, "Your Secret for Undercover")
        self.assertNotIn("undercover", unc_body.lower())

        mw_sub, mw_body = undercover.build_email(mr_whites[0])
        self.assertIn("YOU HAVE NO WORD", mw_body)


class TestUnifiedFlaskAPIAndPrivacy(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_file.close()
        self.db_path = self.temp_file.name
        os.environ["DATABASE_PATH"] = self.db_path
        db.init_db(self.db_path)

        active_game.clear()
        app.config["TESTING"] = True
        self.client = app.test_client()

        self.players = [
            db.add_player(f"Player {i}", f"p{i}@example.com", in_game=True, db_path=self.db_path)
            for i in range(1, 6)
        ]

    def tearDown(self):
        os.environ.pop("DATABASE_PATH", None)
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except OSError:
                pass
        active_game.clear()

    def test_games_manifest_contains_all_three_games(self):
        res = self.client.get("/api/games")
        self.assertEqual(res.status_code, 200)
        game_ids = [g["id"] for g in res.get_json()["games"]]
        self.assertEqual(game_ids, ["mafia", "spyfall", "undercover"])

    def test_dashboard_includes_theme_toggle_and_timer(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        self.assertIn("btnThemeToggle", html)
        self.assertIn("White Theme", html)
        self.assertIn("Discussion Timer", html)
        self.assertIn("01:40", html)
        self.assertIn("spinnerCard", html)
        self.assertIn("Who Starts First?", html)
        self.assertIn("/about", html)

    def test_about_page_renders_all_games_and_rounds_info(self):
        res = self.client.get("/about")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        self.assertIn("Mafia", html)
        self.assertIn("Spyfall", html)
        self.assertIn("Undercover", html)
        self.assertIn("How Many Rounds", html)

    def test_mafia_validation_minimum_and_overflow(self):
        db.toggle_player_status(self.players[0]["id"], False, db_path=self.db_path)
        db.toggle_player_status(self.players[1]["id"], False, db_path=self.db_path)

        res = self.client.post("/api/game/assign-and-send", json={"mafia_count": 1, "detective_enabled": True})
        self.assertEqual(res.status_code, 400)
        self.assertIn("Minimum 4 active players", res.get_json()["error"])

        db.toggle_player_status(self.players[0]["id"], True, db_path=self.db_path)
        db.toggle_player_status(self.players[1]["id"], True, db_path=self.db_path)

        res_overflow = self.client.post("/api/game/start", json={
            "game_id": "mafia",
            "settings": {"mafia_count": 4, "detective_enabled": True},
        })
        self.assertEqual(res_overflow.status_code, 400)
        self.assertIn("exceed the number of active players", res_overflow.get_json()["error"])

    @patch("mailer.create_smtp_session")
    @patch.dict(os.environ, {"GMAIL_ADDRESS": "test@gmail.com", "GMAIL_APP_PASSWORD": "secretpassword123"})
    def test_mafia_strict_privacy_and_reveal_blocked(self, mock_smtp):
        """Mafia start must NEVER leak roles and /api/game/reveal MUST be blocked."""
        mock_server = MagicMock()
        mock_smtp.return_value = mock_server

        res = self.client.post("/api/game/start", json={
            "game_id": "mafia",
            "settings": {"mafia_count": 2, "detective_enabled": True, "mafia_know_each_other": True},
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertFalse(data["allow_reveal"])
        self.assertEqual(data["summary"]["sent"], 5)

        for item in data["results"]:
            self.assertEqual(item["status"], "sent")
            self.assertNotIn("role", item)

        # Explicitly verify reveal is blocked for Mafia
        rev_res = self.client.post("/api/game/reveal")
        self.assertEqual(rev_res.status_code, 400)
        self.assertIn("disabled for Mafia", rev_res.get_json()["error"])

    @patch.dict(os.environ, {"MOCK_EMAIL_SENDING": "true"})
    def test_spyfall_zero_leak_until_reveal(self):
        """Spyfall hides secrets until host explicitly calls /api/game/reveal."""
        start_res = self.client.post("/api/game/start", json={
            "game_id": "spyfall",
            "settings": {"num_spies": 1, "give_roles": True},
        })
        self.assertEqual(start_res.status_code, 200)
        start_data = start_res.get_json()
        self.assertTrue(start_data["allow_reveal"])
        self.assertIsNotNone(start_data["starter_player"])
        for dr in start_data["delivery_results"]:
            self.assertNotIn("location", dr)
            self.assertNotIn("is_spy", dr)
            self.assertNotIn("role", dr)

        pre_status = self.client.get("/api/game/status").get_json()
        self.assertFalse(pre_status["revealed"])
        self.assertIsNone(pre_status["reveal"])

        rev_res = self.client.post("/api/game/reveal")
        self.assertEqual(rev_res.status_code, 200)
        rev_data = rev_res.get_json()
        self.assertIn("secret_answer", rev_data["reveal"])
        self.assertIn("spies", rev_data["reveal"])

    @patch("mailer.create_smtp_session")
    @patch.dict(os.environ, {"GMAIL_ADDRESS": "test@gmail.com", "GMAIL_APP_PASSWORD": "secretpassword123"})
    def test_retry_failed_emails(self, mock_smtp):
        mock_server = MagicMock()
        call_count = [0]

        def side_effect_send(msg):
            call_count[0] += 1
            if call_count[0] == 1:
                raise Exception("Simulated network timeout")

        mock_server.send_message.side_effect = side_effect_send
        mock_smtp.return_value = mock_server

        res = self.client.post("/api/game/start", json={
            "game_id": "mafia",
            "settings": {"mafia_count": 1, "detective_enabled": True},
        })
        data = res.get_json()
        self.assertEqual(data["summary"]["failed"], 1)
        self.assertEqual(data["summary"]["sent"], 4)

        mock_server.send_message.side_effect = None
        retry_res = self.client.post("/api/game/retry-failed")
        retry_data = retry_res.get_json()
        self.assertTrue(retry_data["success"])
        self.assertEqual(retry_data["summary"]["sent"], 5)
        self.assertEqual(retry_data["summary"]["failed"], 0)
        for item in retry_data["results"]:
            self.assertNotIn("role", item)

    def test_new_game_wipes_memory_keeps_players(self):
        active_game.has_active_game = True
        active_game.game_id = "mafia"
        active_game._secret_assignments[1] = {"role": "Mafia"}
        active_game.delivery_status[1] = {"status": "sent"}

        res = self.client.post("/api/game/new")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(active_game.has_active_game)
        self.assertEqual(len(active_game._secret_assignments), 0)
        self.assertEqual(len(db.get_all_players(self.db_path)), 5)


if __name__ == "__main__":
    unittest.main()
