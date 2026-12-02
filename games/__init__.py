"""
Game Registry and Module Loader for Party & Mafia Games Manager.
Automatically discovers game modules in the games/ package.

Each game module implements:
- GAME_ID: str
- GAME_NAME: str
- DESCRIPTION: str
- MIN_PLAYERS: int
- ALLOW_REVEAL: bool (False for Mafia so host can NEVER see roles)
- SHOW_STARTER_PLAYER: bool
- get_settings_schema(): list of setting definitions
- get_counts_summary(settings, players): dict of counts ONLY
- validate(settings, players) -> list[str]
- assign(settings, players) -> list[dict]
- build_email(assignment) -> tuple[str, str]
- (optional) build_email_html(assignment) -> str
- (optional, if ALLOW_REVEAL=True) get_reveal(assignments) -> dict
"""

import importlib
import os
import pkgutil
from typing import Any, Dict, List

_GAMES_CACHE: Dict[str, Any] = {}

# Preferred display order in the switcher
_PREFERRED_ORDER = ["mafia", "spyfall", "undercover"]


def load_game_modules() -> Dict[str, Any]:
    """Scan and load all game modules in the games package."""
    global _GAMES_CACHE
    package_dir = os.path.dirname(__file__)

    for _, module_name, is_pkg in pkgutil.iter_modules([package_dir]):
        if is_pkg or module_name.startswith("_"):
            continue
        try:
            mod = importlib.import_module(f"games.{module_name}")
            game_id = getattr(mod, "GAME_ID", None)
            if (
                game_id
                and hasattr(mod, "validate")
                and hasattr(mod, "assign")
                and hasattr(mod, "build_email")
            ):
                _GAMES_CACHE[game_id] = mod
        except Exception as e:
            print(f"[Game Loader] Warning: Failed to load game module '{module_name}': {e}")

    return _GAMES_CACHE


def get_game(game_id: str):
    """Retrieve a game module by its game_id."""
    games = load_game_modules()
    if game_id not in games:
        raise ValueError(f"Unknown game mode: '{game_id}'. Available: {list(games.keys())}")
    return games[game_id]


def get_available_games() -> List[Dict[str, Any]]:
    """Return a list of available games with metadata for the dashboard."""
    games = load_game_modules()

    def sort_key(gid: str):
        return (_PREFERRED_ORDER.index(gid) if gid in _PREFERRED_ORDER else 999, gid)

    manifest = []
    for gid in sorted(games.keys(), key=sort_key):
        mod = games[gid]
        categories = mod.get_categories() if hasattr(mod, "get_categories") else []
        settings_schema = mod.get_settings_schema() if hasattr(mod, "get_settings_schema") else []

        manifest.append({
            "id": gid,
            "name": getattr(mod, "GAME_NAME", gid.title()),
            "icon": getattr(mod, "GAME_ICON", "🎲"),
            "description": getattr(mod, "DESCRIPTION", ""),
            "min_players": getattr(mod, "MIN_PLAYERS", 4),
            "allow_reveal": getattr(mod, "ALLOW_REVEAL", True),
            "show_starter_player": getattr(mod, "SHOW_STARTER_PLAYER", True),
            "categories": categories,
            "settings_schema": settings_schema,
        })
    return manifest
