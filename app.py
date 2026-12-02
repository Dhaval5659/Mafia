"""
Party & Mafia Game Manager - Unified Flask Application
------------------------------------------------------
A local web application for offline party game moderators/hosts supporting:
- Mafia (strict zero-reveal: host can NEVER see roles)
- Spyfall (with optional End Game & Reveal)
- Undercover (with optional End Game & Reveal)

STRICT PRIVACY / SECURITY CONTRACT:
- No role, location, or secret word is EVER written to SQLite, JSON files,
  console output, or server logs.
- Secret assignments exist ONLY in server memory during an active game
  to support email delivery and retries.
- For Mafia, ALLOW_REVEAL is False: roles are NEVER returned by any API endpoint.
- Resetting the game ("New Game") or stopping the server permanently wipes memory.
"""

import logging
import os
import random
import secrets
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

import database as db
import games
import mailer

# Load environment variables from .env
load_dotenv()

# Configure server logger strictly to avoid secret leaks
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("PartyMafiaApp")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", secrets.token_hex(16))

# Initialize SQLite database on startup
db.init_db()


class InMemGameSession:
    """
    Manages secret game assignments in server memory ONLY.
    Under NO circumstance is secret data written to disk or logged.
    """

    def __init__(self):
        self.has_active_game: bool = False
        self.game_id: Optional[str] = None
        self.game_name: Optional[str] = None
        self.allow_reveal: bool = False
        self.show_starter_player: bool = False
        self.starter_player: Optional[str] = None
        self.settings: Dict[str, Any] = {}
        self.revealed: bool = False
        # Dict[player_id, Dict] - private assignments kept strictly in memory
        self._secret_assignments: Dict[int, Dict[str, Any]] = {}
        # Dict[player_id, Dict] - public delivery tracking (NEVER contains secrets)
        self.delivery_status: Dict[int, Dict[str, Any]] = {}

    def clear(self) -> None:
        """Wipe all secret assignments and delivery tracking from memory."""
        self.has_active_game = False
        self.game_id = None
        self.game_name = None
        self.allow_reveal = False
        self.show_starter_player = False
        self.starter_player = None
        self.settings = {}
        self.revealed = False
        self._secret_assignments.clear()
        self.delivery_status.clear()

    def get_public_delivery_results(self) -> List[Dict[str, Any]]:
        """Return delivery status for all players in the active game (NEVER secrets)."""
        return list(self.delivery_status.values())

    def get_summary(self) -> Dict[str, int]:
        """Return counts of sent and failed emails."""
        total = len(self.delivery_status)
        sent = sum(1 for item in self.delivery_status.values() if item.get("status") == "sent")
        failed = sum(1 for item in self.delivery_status.values() if item.get("status") == "failed")
        return {"total": total, "sent": sent, "failed": failed}


# Singleton active game state in server memory
active_game = InMemGameSession()


# --------------------------------------------------------------------------
# Frontend Route
# --------------------------------------------------------------------------

@app.route("/")
def index():
    """Render the unified Party & Mafia Game Manager dashboard."""
    return render_template("index.html")


@app.route("/about")
def about():
    """Render the About & Game Rules Guide page."""
    return render_template("about.html")


# --------------------------------------------------------------------------
# Player Management API Endpoints
# --------------------------------------------------------------------------

@app.route("/api/players", methods=["GET"])
def api_get_players():
    """Return all saved players (names, emails, in_game status)."""
    players = db.get_all_players()
    return jsonify({"success": True, "players": players})


@app.route("/api/players", methods=["POST"])
def api_add_player():
    """Add a new player with email validation and duplicate check."""
    data = request.get_json(silent=True) or {}
    name = data.get("name", "")
    email = data.get("email", "")
    in_game = data.get("in_game", True)

    try:
        new_player = db.add_player(name, email, in_game=bool(in_game))
        logger.info("Added player: %s", new_player["email"])
        return jsonify({"success": True, "player": new_player}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        logger.error("Error adding player: %s", str(e))
        return jsonify({"success": False, "error": "Database error while adding player."}), 500


@app.route("/api/players/<int:player_id>/toggle", methods=["POST"])
def api_toggle_player(player_id: int):
    """Toggle a player's in_game status (ON = included, OFF = skipped)."""
    data = request.get_json(silent=True) or {}
    in_game = data.get("in_game", None)
    if in_game is not None:
        in_game = bool(in_game)

    updated = db.toggle_player_status(player_id, in_game)
    if not updated:
        return jsonify({"success": False, "error": "Player not found."}), 404

    return jsonify({
        "success": True,
        "player_id": player_id,
        "in_game": updated["in_game"],
        "player": updated,
    })


@app.route("/api/players/toggle-all", methods=["POST"])
@app.route("/api/players/toggle_all", methods=["POST"])
def api_toggle_all_players():
    """Set in_game status for all players (Select All / Deselect All)."""
    data = request.get_json(silent=True) or {}
    in_game = bool(data.get("in_game", True))

    affected = db.set_all_players_status(in_game)
    players = db.get_all_players()
    return jsonify({"success": True, "affected": affected, "in_game": in_game, "players": players})


@app.route("/api/players/clear", methods=["POST"])
def api_clear_players():
    """Delete all saved players from roster."""
    db.clear_all_players()
    logger.info("Cleared all players from roster.")
    return jsonify({"success": True, "players": []})


@app.route("/api/players/<int:player_id>", methods=["DELETE"])
def api_delete_player(player_id: int):
    """Delete a player by ID."""
    deleted = db.delete_player(player_id)
    if not deleted:
        return jsonify({"success": False, "error": "Player not found."}), 404

    return jsonify({"success": True, "message": "Player deleted."})


# --------------------------------------------------------------------------
# SMTP Status / Health Check Endpoint
# --------------------------------------------------------------------------

@app.route("/api/smtp/status", methods=["GET"])
def api_smtp_status():
    """Check if Gmail credentials exist in .env and optionally test SMTP login."""
    gmail_addr, app_pwd, is_mock = mailer.get_smtp_credentials()

    if is_mock:
        return jsonify({
            "configured": True,
            "sender_email": "Mock Mode",
            "connected": True,
            "message": "Mock email mode enabled.",
        })

    if not gmail_addr or not app_pwd:
        return jsonify({
            "configured": False,
            "sender_email": None,
            "connected": False,
            "message": "GMAIL_ADDRESS or GMAIL_APP_PASSWORD is not set in .env.",
        })

    parts = gmail_addr.split("@")
    masked_email = f"{parts[0][:3]}***@{parts[1]}" if len(parts) == 2 and len(parts[0]) >= 3 else gmail_addr

    if request.args.get("test") == "1":
        success, msg = mailer.test_smtp_connection(gmail_addr, app_pwd)
        return jsonify({
            "configured": True,
            "sender_email": masked_email,
            "connected": success,
            "message": msg,
        })

    return jsonify({
        "configured": True,
        "sender_email": masked_email,
        "connected": True,
        "message": "Gmail credentials configured in .env.",
    })


# --------------------------------------------------------------------------
# Game Registry, Counts & Validation Endpoints
# --------------------------------------------------------------------------

@app.route("/api/games", methods=["GET"])
def api_get_games():
    """Return metadata and settings schema for all available games (Mafia, Spyfall, Undercover)."""
    return jsonify({"success": True, "games": games.get_available_games()})


@app.route("/api/game/counts", methods=["POST"])
def api_game_counts():
    """Return live role/count breakdown (COUNTS ONLY, never player identities)."""
    data = request.get_json(silent=True) or {}
    game_id = data.get("game_id", "mafia")
    settings = data.get("settings", {})

    active_players = db.get_active_players()
    try:
        mod = games.get_game(game_id)
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400

    counts = mod.get_counts_summary(settings, active_players)
    return jsonify({"success": True, "counts": counts})


@app.route("/api/game/validate", methods=["POST"])
def api_validate_game():
    """Validate selected game settings against currently active players."""
    data = request.get_json(silent=True) or {}
    game_id = data.get("game_id", "mafia")
    settings = data.get("settings", {})

    active_players = db.get_active_players()
    try:
        mod = games.get_game(game_id)
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400

    errors = mod.validate(settings, active_players)
    return jsonify({
        "success": True,
        "valid": len(errors) == 0,
        "errors": errors,
        "active_player_count": len(active_players),
    })


# --------------------------------------------------------------------------
# Game Execution, Email Dispatch, Retry, Reveal & Reset
# --------------------------------------------------------------------------

@app.route("/api/game/status", methods=["GET"])
def api_game_status():
    """
    Return current game delivery status.
    - For Mafia (allow_reveal=False): NEVER returns roles.
    - For Spyfall/Undercover: returns reveal ONLY after host calls /api/game/reveal.
    """
    if not active_game.has_active_game:
        return jsonify({
            "has_active_game": False,
            "results": [],
            "delivery_results": [],
            "summary": {"total": 0, "sent": 0, "failed": 0},
        })

    res: Dict[str, Any] = {
        "has_active_game": True,
        "game_id": active_game.game_id,
        "game_name": active_game.game_name,
        "allow_reveal": active_game.allow_reveal,
        "show_starter_player": active_game.show_starter_player,
        "starter_player": active_game.starter_player,
        "results": active_game.get_public_delivery_results(),
        "delivery_results": active_game.get_public_delivery_results(),
        "summary": active_game.get_summary(),
        "revealed": active_game.revealed if active_game.allow_reveal else False,
        "reveal": None,
    }

    if active_game.allow_reveal and active_game.revealed and active_game.game_id:
        mod = games.get_game(active_game.game_id)
        if hasattr(mod, "get_reveal"):
            res["reveal"] = mod.get_reveal(list(active_game._secret_assignments.values()))

    return jsonify(res)


@app.route("/api/game/start", methods=["POST"])
@app.route("/api/game/assign-and-send", methods=["POST"])
def api_start_game():
    """
    Assign secret roles/words/locations to active players and email each player.
    Supports both:
      - Unified payload: {"game_id": "mafia"|"spyfall"|"undercover", "settings": {...}}
      - Legacy Mafia payload: {"mafia_count": 1, "detective_enabled": true, "mafia_know_each_other": true}
    STRICT GUARANTEE: Never returns secrets in the response or logs them.
    """
    data = request.get_json(silent=True) or {}

    if "game_id" in data:
        game_id = data.get("game_id", "mafia")
        settings = data.get("settings", {})
    else:
        game_id = "mafia"
        settings = {
            "mafia_count": data.get("mafia_count", 1),
            "detective_enabled": data.get("detective_enabled", True),
            "mafia_know_each_other": data.get("mafia_know_each_other", False),
        }

    try:
        mod = games.get_game(game_id)
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400

    active_players = db.get_active_players()
    errors = mod.validate(settings, active_players)
    if errors:
        return jsonify({"success": False, "error": errors[0], "errors": errors}), 400

    gmail_addr, app_pwd, is_mock = mailer.get_smtp_credentials()
    if not is_mock and (not gmail_addr or not app_pwd):
        return jsonify({
            "success": False,
            "error": "GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be configured in your .env file.",
        }), 400

    # Pick random starter player if the game mode displays one (Spyfall / Undercover)
    show_starter = getattr(mod, "SHOW_STARTER_PLAYER", True)
    starter_name: Optional[str] = None
    if show_starter and active_players:
        starter_name = random.SystemRandom().choice(active_players)["name"]

    # Assign secrets in memory only
    assignments = mod.assign(settings, active_players)

    logger.info("Game '%s' started with %d active players.", game_id, len(active_players))

    build_html_func = getattr(mod, "build_email_html", None)
    delivery_map = mailer.send_batch_emails(assignments, mod.build_email, build_html_func=build_html_func)

    # Save game state in memory ONLY
    active_game.clear()
    active_game.has_active_game = True
    active_game.game_id = game_id
    active_game.game_name = getattr(mod, "GAME_NAME", game_id.title())
    active_game.allow_reveal = getattr(mod, "ALLOW_REVEAL", True)
    active_game.show_starter_player = show_starter
    active_game.starter_player = starter_name
    active_game.settings = settings
    active_game.revealed = False

    for a in assignments:
        active_game._secret_assignments[a["player_id"]] = a
    active_game.delivery_status = delivery_map

    results = active_game.get_public_delivery_results()
    summary = active_game.get_summary()

    return jsonify({
        "success": True,
        "game_id": active_game.game_id,
        "game_name": active_game.game_name,
        "allow_reveal": active_game.allow_reveal,
        "show_starter_player": active_game.show_starter_player,
        "starter_player": active_game.starter_player,
        "results": results,
        "delivery_results": results,
        "summary": summary,
        "has_failed": summary["failed"] > 0,
    })


@app.route("/api/game/retry", methods=["POST"])
@app.route("/api/game/retry-failed", methods=["POST"])
def api_retry_failed():
    """
    Retry sending emails ONLY for failed deliveries (or a specified player_id).
    Uses the in-memory assignment and NEVER exposes secrets.
    """
    if not active_game.has_active_game or not active_game.game_id:
        return jsonify({"success": False, "error": "No active game found to retry."}), 400

    data = request.get_json(silent=True) or {}
    target_player_id = data.get("player_id")
    if target_player_id is not None:
        try:
            target_player_id = int(target_player_id)
        except (ValueError, TypeError):
            pass

    target_ids = []
    for pid, item in active_game.delivery_status.items():
        if target_player_id is not None:
            if pid == target_player_id:
                target_ids.append(pid)
        elif item.get("status") == "failed":
            target_ids.append(pid)

    if not target_ids:
        results = active_game.get_public_delivery_results()
        return jsonify({
            "success": True,
            "message": "No failed emails to retry.",
            "retried_count": 0,
            "results": results,
            "delivery_results": results,
            "summary": active_game.get_summary(),
        })

    gmail_addr, app_pwd, is_mock = mailer.get_smtp_credentials()
    if not is_mock and (not gmail_addr or not app_pwd):
        return jsonify({"success": False, "error": "Gmail credentials missing from .env."}), 400

    mod = games.get_game(active_game.game_id)
    build_html_func = getattr(mod, "build_email_html", None)

    assignments_to_retry = [
        active_game._secret_assignments[pid]
        for pid in target_ids
        if pid in active_game._secret_assignments
    ]

    retry_map = mailer.send_batch_emails(
        assignments_to_retry,
        mod.build_email,
        build_html_func=build_html_func,
    )

    for pid, status_obj in retry_map.items():
        active_game.delivery_status[pid] = status_obj

    results = active_game.get_public_delivery_results()
    summary = active_game.get_summary()

    return jsonify({
        "success": True,
        "retried_count": len(assignments_to_retry),
        "results": results,
        "delivery_results": results,
        "summary": summary,
        "has_failed": summary["failed"] > 0,
    })


@app.route("/api/game/reveal", methods=["POST"])
def api_reveal_game():
    """
    End Game & Reveal (ONLY allowed for Spyfall / Undercover).
    STRICTLY BLOCKED for Mafia so the host can never see roles.
    """
    if not active_game.has_active_game or not active_game.game_id:
        return jsonify({"success": False, "error": "No active game to reveal."}), 400

    if not active_game.allow_reveal:
        return jsonify({
            "success": False,
            "error": "Reveal is disabled for Mafia. Host must never see player roles.",
        }), 400

    mod = games.get_game(active_game.game_id)
    if not hasattr(mod, "get_reveal"):
        return jsonify({"success": False, "error": "This game mode does not support reveal."}), 400

    active_game.revealed = True
    reveal_data = mod.get_reveal(list(active_game._secret_assignments.values()))
    logger.info("Game '%s' ended and revealed by host.", active_game.game_id)

    return jsonify({
        "success": True,
        "game_id": active_game.game_id,
        "game_name": active_game.game_name,
        "reveal": reveal_data,
    })


@app.route("/api/game/new", methods=["POST"])
@app.route("/api/game/reset", methods=["POST"])
def api_reset_game():
    """
    'New Game' action:
    Wipes all secret assignments and delivery tracking from memory.
    Keeps all saved players in SQLite intact.
    """
    active_game.clear()
    logger.info("New game started; in-memory game state wiped.")
    return jsonify({
        "success": True,
        "message": "Game reset successfully. Previous assignment wiped from memory.",
    })


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug_mode = os.getenv("DEBUG", os.getenv("FLASK_DEBUG", "False")).lower() in ("true", "1", "yes")
    print("==================================================")
    print(f"  Game Manager running at http://localhost:{port}")
    print(f"  Games available: {[g['name'] for g in games.get_available_games()]}")
    print("==================================================")
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
