"""
Mafia Game Module.

Rules:
- Host sets Number of Mafia freely (1 or 2, min 1).
- Doctor is always included (1).
- Detective is optional (ON/OFF toggle).
- Citizens fill the remaining active players.
- Optional "Mafia know each other": if enabled with 2+ Mafia, lists fellow Mafia names.

STRICT PRIVACY / SECURITY CONTRACT:
- ALLOW_REVEAL = False: The host must NEVER see any player's role, even at game end.
- Emails use discreet, low-profile mobile-safe styling (no colored background badge,
  compact 16px text) so nearby players cannot peek at the role on someone's phone.
"""

import html
import random
from typing import Any, Dict, List, Optional, Tuple

GAME_ID = "mafia"
GAME_NAME = "Mafia"
GAME_ICON = "🕵️‍♂️"
DESCRIPTION = "Secretly eliminate the town or uncover the Mafia through day discussions and voting."
MIN_PLAYERS = 4
ALLOW_REVEAL = False
SHOW_STARTER_PLAYER = False

ROLE_DESCRIPTIONS = {
    "Mafia": (
        "Secretly eliminates one player each night with your fellow Mafia members.\n"
        "During the day, blend in with the citizens and avoid suspicion at all costs."
    ),
    "Doctor": (
        "Each night, choose one player to save from elimination.\n"
        "You may protect yourself or another player, but choose wisely!"
    ),
    "Detective": (
        "Each night, investigate one player to learn if they are Mafia.\n"
        "Use your information carefully during day discussions without exposing your identity."
    ),
    "Citizen": (
        "You have no special night powers.\n"
        "Work with your fellow citizens to find and eliminate the Mafia through discussion and voting."
    ),
}


def get_settings_schema() -> List[Dict[str, Any]]:
    """Return schema defining available settings for Mafia."""
    return [
        {
            "id": "mafia_count",
            "name": "Number of Mafia",
            "type": "number",
            "default": 1,
            "min": 1,
            "max": 2,
            "help": "Set freely by host (1 or 2). Minimum 1.",
        },
        {
            "id": "doctor_fixed",
            "name": "Doctor",
            "type": "fixed",
            "value_label": "1 (Fixed)",
            "help": "Always included in every Mafia game.",
        },
        {
            "id": "detective_enabled",
            "name": "Include Detective",
            "type": "checkbox",
            "default": True,
            "help": "Investigate one player each night to learn if they are Mafia.",
        },
        {
            "id": "mafia_know_each_other",
            "name": "Mafia know each other",
            "type": "checkbox",
            "default": True,
            "help": "If enabled and 2+ Mafia are playing, Mafia emails list fellow partners.",
        },
    ]


def _parse_settings(settings: Dict[str, Any]) -> Tuple[int, bool, bool]:
    try:
        mafia_count = int(settings.get("mafia_count", 1))
    except (ValueError, TypeError):
        mafia_count = 1
    detective_enabled = bool(settings.get("detective_enabled", True))
    mafia_know_each_other = bool(settings.get("mafia_know_each_other", True))
    return mafia_count, detective_enabled, mafia_know_each_other


def get_counts_summary(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return count breakdown for Mafia (Counts ONLY, never who has which role)."""
    total = len(players)
    mafia_count, detective_enabled, _ = _parse_settings(settings)
    doctor_count = 1
    detective_count = 1 if detective_enabled else 0
    citizens = max(0, total - (mafia_count + doctor_count + detective_count))

    parts = [f"{mafia_count} Mafia", f"{doctor_count} Doctor"]
    if detective_count:
        parts.append("1 Detective")
    parts.append(f"{citizens} Citizen{'s' if citizens != 1 else ''}")

    summary_text = f"{total} players: {', '.join(parts)}"
    pills = [
        {"label": f"{mafia_count} Mafia", "style": "mafia"},
        {"label": f"{doctor_count} Doctor", "style": "doctor"},
    ]
    if detective_count:
        pills.append({"label": "1 Detective", "style": "detective"})
    pills.append({"label": f"{citizens} Citizen{'s' if citizens != 1 else ''}", "style": "citizen"})

    return {
        "total": total,
        "mafia": mafia_count,
        "doctor": doctor_count,
        "detective": detective_count,
        "citizens": citizens,
        "summary_text": summary_text,
        "pills": pills,
    }


def validate(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> List[str]:
    """Validate settings and active player count for Mafia."""
    errors: List[str] = []
    total_active = len(players)

    if total_active < MIN_PLAYERS:
        errors.append(f"Minimum {MIN_PLAYERS} active players required to start Mafia (currently {total_active}).")

    try:
        mafia_count = int(settings.get("mafia_count", 1))
    except (ValueError, TypeError):
        errors.append("Number of Mafia must be a valid integer.")
        return errors

    if mafia_count < 1:
        errors.append("Number of Mafia must be at least 1.")

    detective_enabled = bool(settings.get("detective_enabled", True))
    special_roles_count = mafia_count + 1 + (1 if detective_enabled else 0)

    if total_active >= MIN_PLAYERS and special_roles_count > total_active:
        errors.append(
            f"Special roles ({special_roles_count}: {mafia_count} Mafia + 1 Doctor"
            f"{' + 1 Detective' if detective_enabled else ''}) exceed the number of active players ({total_active})."
        )

    return errors


def assign(settings: Dict[str, Any], players: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Randomly assign Mafia roles using cryptographically secure SystemRandom.
    Returns list of assignment dicts (kept in server memory only).
    """
    mafia_count, detective_enabled, mafia_know_each_other = _parse_settings(settings)
    total_active = len(players)
    doctor_count = 1
    detective_count = 1 if detective_enabled else 0
    citizen_count = total_active - (mafia_count + doctor_count + detective_count)

    roles_pool: List[str] = (
        ["Mafia"] * mafia_count
        + ["Doctor"] * doctor_count
        + ["Detective"] * detective_count
        + ["Citizen"] * citizen_count
    )

    rng = random.SystemRandom()
    rng.shuffle(roles_pool)

    mafia_member_names: List[str] = []
    if mafia_know_each_other and mafia_count > 1:
        for idx, player in enumerate(players):
            if roles_pool[idx] == "Mafia":
                mafia_member_names.append(player["name"])

    assignments: List[Dict[str, Any]] = []
    for idx, player in enumerate(players):
        assigned_role = roles_pool[idx]
        fellows: Optional[List[str]] = None
        if assigned_role == "Mafia" and mafia_know_each_other:
            fellows = [name for name in mafia_member_names if name != player["name"]]

        assignments.append({
            "player_id": player["id"],
            "player_name": player["name"],
            "player_email": player["email"],
            "game_id": GAME_ID,
            "game_name": GAME_NAME,
            "role": assigned_role,
            "fellow_mafia": fellows,
        })

    return assignments


def build_email(assignment: Dict[str, Any]) -> Tuple[str, str]:
    """Build plain-text subject and body for a Mafia role email."""
    recipient_name = assignment["player_name"]
    role = assignment["role"]
    fellow_mafia = assignment.get("fellow_mafia")
    description = ROLE_DESCRIPTIONS.get(role, "")

    mafia_text_extra = ""
    if role == "Mafia" and fellow_mafia is not None:
        if fellow_mafia:
            names_str = ", ".join(fellow_mafia)
            mafia_text_extra = f"\nFellow Mafia member(s): {names_str}\n"
        else:
            mafia_text_extra = "\nYou are the only Mafia member in this game.\n"

    subject = "Your Mafia Game Role"
    body = (
        f"Hello {recipient_name},\n\n"
        f"YOUR SECRET ROLE: {role.upper()}\n\n"
        f"{description}\n"
        f"{mafia_text_extra}\n"
        f"---------------------------------\n"
        f"Keep your role secret!\n"
        f"Do not show or disclose your role to anyone.\n"
        f"---------------------------------\n"
    )
    return subject, body


def build_email_html(assignment: Dict[str, Any]) -> str:
    """
    Build discreet, mobile-safe HTML email for Mafia:
    - No colored background box on the role
    - Compact 16px text size so nearby people cannot peek on mobile
    """
    recipient_name = html.escape(assignment["player_name"])
    role = html.escape(assignment["role"])
    fellow_mafia = assignment.get("fellow_mafia")
    description = html.escape(ROLE_DESCRIPTIONS.get(assignment["role"], ""))

    mafia_html_extra = ""
    if assignment["role"] == "Mafia" and fellow_mafia is not None:
        if fellow_mafia:
            names_str = html.escape(", ".join(fellow_mafia))
            mafia_html_extra = f"""
            <div style="margin-top: 14px; padding: 12px 16px; border: 1px solid #e2e8f0; border-radius: 8px; text-align: left;">
                <p style="margin: 0; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; color: #64748b;">
                    Fellow Mafia Member(s)
                </p>
                <p style="margin: 4px 0 0 0; font-size: 14px; color: #0f172a; font-weight: 600;">
                    {names_str}
                </p>
            </div>
            """
        else:
            mafia_html_extra = """
            <div style="margin-top: 14px; padding: 12px 16px; border: 1px solid #e2e8f0; border-radius: 8px; text-align: left;">
                <p style="margin: 0; font-size: 13px; color: #64748b; font-style: italic;">
                    You are the only Mafia member in this game.
                </p>
            </div>
            """

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Mafia Game Role</title>
</head>
<body style="margin: 0; padding: 24px; background-color: #0f172a; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #334155;">
    <div style="max-width: 520px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3);">
        
        <!-- Header banner -->
        <div style="background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); padding: 20px; text-align: center; border-bottom: 2px solid #334155;">
            <h1 style="margin: 0; font-size: 18px; letter-spacing: 2px; text-transform: uppercase; color: #f8fafc; font-weight: 700;">
                Mafia Game
            </h1>
            <p style="margin: 4px 0 0 0; font-size: 12px; color: #94a3b8; letter-spacing: 0.5px;">
                CONFIDENTIAL ROLE ASSIGNMENT
            </p>
        </div>

        <!-- Main Body -->
        <div style="padding: 24px 20px; text-align: left;">
            <p style="margin: 0 0 16px 0; font-size: 15px; color: #475569;">
                Hello <strong style="color: #0f172a;">{recipient_name}</strong>,
            </p>

            <!-- Discreet Role Section (No background color, normal compact text size to prevent nearby peeking) -->
            <div style="margin: 0 0 16px 0; padding: 12px 14px; border: 1px solid #e2e8f0; border-radius: 8px; text-align: left;">
                <span style="font-size: 12px; text-transform: uppercase; letter-spacing: 0.8px; color: #64748b; font-weight: 600; display: block; margin-bottom: 4px;">
                    Your Assigned Role
                </span>
                <span style="font-size: 16px; font-weight: 700; color: #0f172a; letter-spacing: 0.5px;">
                    {role}
                </span>
            </div>

            <!-- Role Description Card -->
            <div style="border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px 16px; text-align: left; margin-bottom: 12px;">
                <p style="margin: 0; font-size: 13px; line-height: 1.6; color: #334155; white-space: pre-line;">
                    {description}
                </p>
            </div>

            {mafia_html_extra}

            <!-- Warning Notice -->
            <div style="margin-top: 20px; padding: 10px 14px; border: 1px solid #e2e8f0; border-radius: 6px; text-align: left;">
                <p style="margin: 0; font-size: 12px; font-weight: 600; color: #475569;">
                    &#129323; Keep your role secret!
                </p>
                <p style="margin: 2px 0 0 0; font-size: 11px; color: #64748b;">
                    Do not show your screen or disclose this email to anyone.
                </p>
            </div>
        </div>

        <!-- Footer -->
        <div style="background-color: #f1f5f9; padding: 14px; text-align: center; border-top: 1px solid #e2e8f0;">
            <p style="margin: 0; font-size: 11px; color: #94a3b8;">
                Generated by Party &amp; Mafia Game Manager &bull; Offline Party Game
            </p>
        </div>

    </div>
</body>
</html>
"""
