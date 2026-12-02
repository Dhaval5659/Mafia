"""
Undercover Game Module.

Rules:
- Most players get the same secret word (Civilians).
- 1 or 2 players get a similar but different word (Undercover).
- Optionally 1 player gets NO word (Mr. White).
- Randomness decides which word of the pair goes to Civilians vs Undercover.
- Undercover players are NEVER told they are undercover in their emails!
- Host cannot see secrets before clicking End Game & Reveal.
"""

import json
import os
import random
from typing import Any, Dict, List, Tuple

GAME_ID = "undercover"
GAME_NAME = "Undercover"
GAME_ICON = "🎭"
DESCRIPTION = "Civilians share one word, Undercover has another, and Mr. White has none!"
MIN_PLAYERS = 4
ALLOW_REVEAL = True
SHOW_STARTER_PLAYER = True

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "undercover_words.json")


def _load_words() -> List[Dict[str, Any]]:
    """Load built-in word pairs from data/undercover_words.json."""
    if not os.path.exists(DATA_PATH):
        return []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_categories() -> List[str]:
    """Return sorted unique categories available in words list."""
    words = _load_words()
    return sorted(list(set(w.get("category", "General") for w in words)))


def get_settings_schema() -> List[Dict[str, Any]]:
    """Return schema defining available settings for Undercover."""
    return [
        {
            "id": "num_undercover",
            "name": "Number of Undercover Players",
            "type": "select",
            "default": 1,
            "options": [
                {"value": 1, "label": "1 Undercover Player"},
                {"value": 2, "label": "2 Undercover Players"},
            ],
            "help": "Number of players receiving the alternate word (must be less than half the players).",
        },
        {
            "id": "mr_white",
            "name": "Include Mr. White (Blank-word player)",
            "type": "checkbox",
            "default": False,
            "help": "1 player receives NO word at all and must guess the civilians' word if voted out.",
        },
        {
            "id": "word_source",
            "name": "Word Pair Source",
            "type": "select",
            "default": "all",
            "options": [{"value": "all", "label": "Random from built-in list"}]
            + [{"value": cat, "label": f"Category: {cat}"} for cat in get_categories()],
            "help": "Choose all word pairs or a specific category.",
        },
    ]


def get_counts_summary(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return count breakdown for Undercover (Counts ONLY, no secrets)."""
    total = len(players)
    try:
        num_undercover = int(settings.get("num_undercover", 1))
    except (ValueError, TypeError):
        num_undercover = 1

    mr_white = bool(settings.get("mr_white", False))
    num_mr_white = 1 if (mr_white and total >= 4) else 0
    num_civilians = max(0, total - num_undercover - num_mr_white)

    parts = [f"{num_civilians} Civilian{'s' if num_civilians != 1 else ''}"]
    parts.append(f"{num_undercover} Undercover")
    if num_mr_white:
        parts.append("1 Mr. White")

    summary_text = f"{total} players: {', '.join(parts)}"
    pills = [
        {"label": f"{num_civilians} Civilian{'s' if num_civilians != 1 else ''}", "style": "citizen"},
        {"label": f"{num_undercover} Undercover", "style": "mafia"},
    ]
    if num_mr_white:
        pills.append({"label": "1 Mr. White", "style": "detective"})

    return {
        "total": total,
        "civilians": num_civilians,
        "undercover": num_undercover,
        "mr_white": num_mr_white,
        "summary_text": summary_text,
        "pills": pills,
    }


def validate(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> List[str]:
    """Validate settings and player list for Undercover."""
    errors: List[str] = []
    num_players = len(players)

    if num_players < MIN_PLAYERS:
        errors.append(f"Undercover requires at least {MIN_PLAYERS} active players (currently {num_players}).")

    try:
        num_undercover = int(settings.get("num_undercover", 1))
    except (ValueError, TypeError):
        errors.append("Number of Undercover players must be 1 or 2.")
        return errors

    if num_undercover not in (1, 2):
        errors.append("Number of Undercover players must be 1 or 2.")

    if num_players >= 2 and num_undercover >= num_players / 2:
        errors.append(
            f"Number of Undercover players ({num_undercover}) must be strictly less than half the active players ({num_players})."
        )

    mr_white = bool(settings.get("mr_white", False))
    num_mr_white = 1 if mr_white else 0
    num_civilians = num_players - num_undercover - num_mr_white

    if num_civilians <= num_undercover:
        errors.append(
            f"Civilians ({num_civilians}) must strictly outnumber Undercover players ({num_undercover}). "
            f"Try reducing special roles or enabling more players."
        )

    word_source = settings.get("word_source", "all")
    words = _load_words()
    if not words:
        errors.append("No word pairs available in data/undercover_words.json.")
    elif word_source != "all":
        matching = [w for w in words if w.get("category") == word_source]
        if not matching:
            errors.append(f"No word pairs found for category '{word_source}'.")

    return errors


def assign(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Randomly assign Undercover words and roles using cryptographically secure RNG.
    Returns list of assignment dicts (one per player).
    """
    rng = random.SystemRandom()

    words = _load_words()
    word_source = settings.get("word_source", "all")
    if word_source != "all":
        pool = [w for w in words if w.get("category") == word_source]
        if not pool:
            pool = words
    else:
        pool = words

    chosen_entry = rng.choice(pool)
    pair = chosen_entry["pair"]
    category = chosen_entry.get("category", "General")

    pair_copy = pair[:]
    rng.shuffle(pair_copy)
    civilian_word, undercover_word = pair_copy[0], pair_copy[1]

    num_undercover = int(settings.get("num_undercover", 1))
    mr_white = bool(settings.get("mr_white", False))

    shuffled_players = players[:]
    rng.shuffle(shuffled_players)

    undercover_ids = set(p["id"] for p in shuffled_players[:num_undercover])
    remaining_after_unc = shuffled_players[num_undercover:]

    mr_white_id = None
    if mr_white and remaining_after_unc:
        mr_white_id = remaining_after_unc[0]["id"]

    assignments: List[Dict[str, Any]] = []
    for p in players:
        pid = p["id"]
        if pid in undercover_ids:
            role_type = "undercover"
            secret_word = undercover_word
        elif pid == mr_white_id:
            role_type = "mr_white"
            secret_word = None
        else:
            role_type = "civilian"
            secret_word = civilian_word

        assignments.append({
            "player_id": pid,
            "player_name": p["name"],
            "player_email": p["email"],
            "game_id": GAME_ID,
            "game_name": GAME_NAME,
            "role_type": role_type,
            "word": secret_word,
            "civilian_word": civilian_word,
            "undercover_word": undercover_word,
            "category": category,
        })

    return assignments


def build_email(assignment: Dict[str, Any]) -> Tuple[str, str]:
    """
    Build email subject and body for a player in Undercover.
    CRITICAL: Undercover player is NEVER told they are undercover!
    """
    player_name = assignment["player_name"]
    role_type = assignment["role_type"]
    word = assignment.get("word")
    subject = "Your Secret for Undercover"

    if role_type == "mr_white":
        body = (
            f"Hello {player_name},\n\n"
            f"====================================================\n"
            f"*** YOU HAVE NO WORD ***\n"
            f"====================================================\n\n"
            f"You have NO word.\n"
            f"Listen carefully to the others and blend in.\n"
            f"If you are voted out, you get one chance to guess the civilians' word.\n\n"
            f"How to play:\n"
            f"Describe your word in one sentence without saying it, then vote out the odd one.\n\n"
            f"Keep this secret until the game ends!"
        )
    else:
        body = (
            f"Hello {player_name},\n\n"
            f"====================================================\n"
            f"YOUR SECRET WORD IS:\n"
            f"*** {word.upper()} ***\n"
            f"====================================================\n\n"
            f"How to play:\n"
            f"Describe your word in one sentence without saying it, then vote out the odd one.\n\n"
            f"Keep this secret until the game ends!"
        )

    return (subject, body)


def get_reveal(assignments: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate structured reveal summary for when the host clicks End Game & Reveal."""
    if not assignments:
        return {}

    civ_word = assignments[0].get("civilian_word", "")
    unc_word = assignments[0].get("undercover_word", "")
    category = assignments[0].get("category", "")

    civilians = [a["player_name"] for a in assignments if a.get("role_type") == "civilian"]
    undercover = [a["player_name"] for a in assignments if a.get("role_type") == "undercover"]
    mr_white = [a["player_name"] for a in assignments if a.get("role_type") == "mr_white"]

    return {
        "game_id": GAME_ID,
        "game_name": GAME_NAME,
        "category": category,
        "civilian_word": civ_word,
        "undercover_word": unc_word,
        "civilians": civilians,
        "undercover": undercover,
        "mr_white": mr_white[0] if mr_white else None,
    }
