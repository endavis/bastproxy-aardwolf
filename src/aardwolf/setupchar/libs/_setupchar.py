"""Constants and helpers of the setupchar plugin. No bastproxy imports."""

SETTING_SKILL = "skill"
SETTING_GROUP = "group"
DEFAULT_SKILL = "backstab"
GMCP_NAME_PATH = "char.base.name"
EVENT_CHAR_ACTIVE = "ev_libs.api_character_active"


def dtrack_command(skill: object) -> str | None:
    """Return the dtrack command for a skill, or None when the skill is empty or not a str."""
    if not isinstance(skill, str) or not skill.strip():
        return None
    return f"dtrack skill {skill.strip()}"


def group_command(name: object) -> str | None:
    """Return the command that creates a private group named for a character.

    None when the name is empty or not a str.
    """
    if not isinstance(name, str) or not name.strip():
        return None
    return f"group create {name.strip()}! private"
