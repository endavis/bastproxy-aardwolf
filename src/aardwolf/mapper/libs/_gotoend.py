"""The marker echo that says the commands of a goto were carried out. No bastproxy imports.

The original sends a hidden echo after its last command and ends the run when the echo comes back
(aard_GMCP_mapper.xml L2440-2515, L5540).
"""

from ._mapper import _maybe_int

EVENT_GOTO_STARTED = "ev_plugins.client.mapper_goto_started"
EVENT_GOTO_FAILED = "ev_plugins.client.mapper_goto_failed"
GOTO_END_TRIGGER = "goto_end"
# the marker, plain or as ``echo self`` answers it, with or without the AFK prefix
GOTO_END_REGEX = (
    r"^(?:(?:\*\[AFK\]\* )?\w+ echo> )?"
    r"\{bastproxy goto (?P<load>[0-9a-f]{8}) (?P<walk>\d+)\}$"
)
# from this level on, ``echo`` is shown to others and ``echo self`` is not
ECHO_SELF_LEVEL = 202


def goto_end_command(level: object, load: str, walk_id: int) -> str | None:
    """Return the command that echoes the marker of a goto, or None when the level is not known.

    ``load`` names the plugin load that sent it, so an older echo ends nothing.
    """
    number = _maybe_int(level)
    if number is None:
        return None
    echo = "echo self" if number >= ECHO_SELF_LEVEL else "echo"
    return f"{echo} {{bastproxy goto {load} {walk_id}}}"
