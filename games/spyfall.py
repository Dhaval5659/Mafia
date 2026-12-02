"""
Spyfall Game Module.

Rules:
- Everyone except the Spy(s) receives the same secret location.
- Spies receive an email notifying them they are the spy without the location.
- Non-spies may optionally receive distinct roles at that location.
- Spies may optionally know each other's identities.
- Host cannot see secrets before clicking End Game & Reveal.
"""

import json
import os
import random
from typing import Any, Dict, List, Tuple

GAME_ID = "spyfall"
GAME_NAME = "Spyfall"
GAME_ICON = "🌍"
DESCRIPTION = "Find the spy before they figure out the secret location!"
MIN_PLAYERS = 4
ALLOW_REVEAL = True
SHOW_STARTER_PLAYER = True

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "spyfall_locations.json")


def _load_locations() -> List[Dict[str, Any]]:
    """Load built-in locations from data/spyfall_locations.json."""
    if not os.path.exists(DATA_PATH):
        return []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_categories() -> List[str]:
    """Return sorted unique categories available in the locations list."""
    locations = _load_locations()
    return sorted(list(set(loc.get("category", "General") for loc in locations)))


def get_settings_schema() -> List[Dict[str, Any]]:
    """Return schema defining available settings for Spyfall."""
    return [
        {
            "id": "num_spies",
            "name": "Number of Spies",
            "type": "number",
            "default": 1,
            "min": 1,
            "max": 10,
            "help": "Number of spies (must be less than half the active players).",
        },
        {
            "id": "location_source",
            "name": "Location Source",
            "type": "select",
            "default": "all",
            "options": [{"value": "all", "label": "Random from built-in list"}]
            + [{"value": cat, "label": f"Category: {cat}"} for cat in get_categories()],
            "help": "Choose all locations or a specific category.",
        },
        {
            "id": "give_roles",
            "name": "Give non-spies a role at the location",
            "type": "checkbox",
            "default": False,
            "help": "Assigns each non-spy a specific role (e.g. Doctor, Nurse at a Hospital).",
        },
        {
            "id": "spies_know_each_other",
            "name": "Spies know each other",
            "type": "checkbox",
            "default": False,
            "help": "If enabled and there are 2+ spies, spy emails list fellow spies.",
        },
    ]


def get_counts_summary(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return count breakdown for Spyfall (Counts ONLY)."""
    total = len(players)
    try:
        num_spies = int(settings.get("num_spies", 1))
    except (ValueError, TypeError):
        num_spies = 1

    citizens = max(0, total - num_spies)
    summary_text = f"{total} players: {citizens} Citizens, {num_spies} Spy{'s' if num_spies > 1 else ''}"
    pills = [
        {"label": f"{num_spies} Spy{'s' if num_spies > 1 else ''}", "style": "mafia"},
        {"label": f"{citizens} Citizen{'s' if citizens != 1 else ''}", "style": "citizen"},
    ]
    return {
        "total": total,
        "spies": num_spies,
        "citizens": citizens,
        "summary_text": summary_text,
        "pills": pills,
    }


def validate(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> List[str]:
    """Validate settings and player list for Spyfall."""
    errors: List[str] = []
    num_players = len(players)

    if num_players < MIN_PLAYERS:
        errors.append(f"Spyfall requires at least {MIN_PLAYERS} active players (currently {num_players}).")

    try:
        num_spies = int(settings.get("num_spies", 1))
    except (ValueError, TypeError):
        errors.append("Number of spies must be a valid integer.")
        return errors

    if num_spies < 1:
        errors.append("Number of spies must be at least 1.")

    max_spies = (num_players - 1) // 2 if num_players >= 2 else 0
    if num_players >= 2 and num_spies >= num_players / 2:
        errors.append(
            f"Number of spies ({num_spies}) must be strictly less than half the active players "
            f"(maximum {max_spies} spy{'s' if max_spies != 1 else ''} for {num_players} players)."
        )

    loc_source = settings.get("location_source", "all")
    locations = _load_locations()
    if not locations:
        errors.append("No locations available in data/spyfall_locations.json.")
    elif loc_source != "all":
        matching = [loc for loc in locations if loc.get("category") == loc_source]
        if not matching:
            errors.append(f"No locations found for category '{loc_source}'.")

    return errors


def assign(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Randomly assign Spyfall roles and location using cryptographically secure RNG.
    Returns list of assignment dicts (one per player).
    """
    rng = random.SystemRandom()

    locations = _load_locations()
    loc_source = settings.get("location_source", "all")
    if loc_source != "all":
        pool = [loc for loc in locations if loc.get("category") == loc_source]
        if not pool:
            pool = locations
    else:
        pool = locations

    chosen_location = rng.choice(pool)
    loc_name = chosen_location["name"]
    loc_cat = chosen_location.get("category", "General")
    available_roles = chosen_location.get("roles", [])[:]

    num_spies = int(settings.get("num_spies", 1))
    give_roles = bool(settings.get("give_roles", False))
    spies_know_each_other = bool(settings.get("spies_know_each_other", False))

    shuffled_players = players[:]
    rng.shuffle(shuffled_players)
    spy_players = set(p["id"] for p in shuffled_players[:num_spies])

    all_spy_names = [p["name"] for p in players if p["id"] in spy_players]

    non_spy_roles: Dict[Any, str] = {}
    if give_roles and available_roles:
        rng.shuffle(available_roles)
        non_spies = [p for p in shuffled_players if p["id"] not in spy_players]
        for i, p in enumerate(non_spies):
            non_spy_roles[p["id"]] = available_roles[i % len(available_roles)]

    assignments: List[Dict[str, Any]] = []
    for p in players:
        is_spy = p["id"] in spy_players
        fellow_spies: List[str] = []
        if is_spy and spies_know_each_other and len(all_spy_names) > 1:
            fellow_spies = [name for name in all_spy_names if name != p["name"]]

        assignments.append({
            "player_id": p["id"],
            "player_name": p["name"],
            "player_email": p["email"],
            "game_id": GAME_ID,
            "game_name": GAME_NAME,
            "is_spy": is_spy,
            "location": loc_name,
            "category": loc_cat,
            "role": non_spy_roles.get(p["id"]) if (not is_spy and give_roles) else None,
            "give_roles": give_roles,
            "spies_know_each_other": spies_know_each_other,
            "fellow_spies": fellow_spies,
        })

    return assignments


def build_email(assignment: Dict[str, Any]) -> Tuple[str, str]:
    """Build email subject and plain-text body for a single player assignment in Spyfall."""
    player_name = assignment["player_name"]
    is_spy = assignment["is_spy"]
    subject = "Your Secret for Spyfall"

    if is_spy:
        fellow_info = ""
        fellows = assignment.get("fellow_spies", [])
        if assignment.get("spies_know_each_other") and fellows:
            if len(fellows) == 1:
                fellow_info = f"\nYour fellow spy is: {fellows[0]}\n"
            else:
                fellow_info = f"\nYour fellow spies are: {', '.join(fellows)}\n"

        body = (
            f"Hello {player_name},\n\n"
            f"====================================================\n"
            f"YOUR SECRET ROLE:\n"
            f"*** YOU ARE THE SPY ***\n"
            f"====================================================\n\n"
            f"You do not know the location.\n"
            f"Listen to the questions and answers, blend in, and try to guess the location before you are caught.\n"
            f"{fellow_info}\n"
            f"Keep this secret until the game ends!"
        )
    else:
        location = assignment["location"]
        role = assignment.get("role")
        role_text = f"Your role is: {role}\n\n" if role else ""

        body = (
            f"Hello {player_name},\n\n"
            f"====================================================\n"
            f"THE LOCATION IS:\n"
            f"*** {location.upper()} ***\n"
            f"====================================================\n\n"
            f"{role_text}"
            f"How to play:\n"
            f"Ask subtle questions to find the spy without giving away the location.\n"
            f"Do not be too obvious, or the Spy will guess the location!\n\n"
            f"Keep this secret until the game ends!"
        )

    return (subject, body)


def get_reveal(assignments: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate structured reveal summary for when the host clicks End Game & Reveal."""
    if not assignments:
        return {}

    location = assignments[0].get("location", "Unknown")
    category = assignments[0].get("category", "")
    spies = [a["player_name"] for a in assignments if a.get("is_spy")]
    non_spies = [
        {"name": a["player_name"], "role": a.get("role")}
        for a in assignments
        if not a.get("is_spy")
    ]

    return {
        "game_id": GAME_ID,
        "game_name": GAME_NAME,
        "secret_answer": location,
        "category": category,
        "spies": spies,
        "non_spies": non_spies,
        "roles_enabled": any(a.get("role") for a in assignments),
    }
