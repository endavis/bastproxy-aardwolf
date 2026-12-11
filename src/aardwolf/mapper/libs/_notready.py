"""Lines that say the character cannot move during a walk. No bastproxy imports.

Verified against the original aard_GMCP_mapper.xml (L773-777, L792-854, L2387, L2451-2459). The
original only stops the run; the wake or stand and the one resume are added here.
"""

from dataclasses import dataclass

from ._grid import GRID_REFUSAL_REGEX

GROUP_STOP = "stop"
STOP_REPLY_TRIGGER = "stop_reply"
STOP_REPLY_REGEX = r"^(-- Input Cancelled --|There are no commands in your queue to cancel\.)$"
# seconds to wait for the MUD to answer the stop before the wait ends without a resume
STOP_REPLY_TIMEOUT = 5.0
# GMCP room.wrongdir: the MUD says the last move went the wrong way (original L5523)
EVENT_GMCP_WRONGDIR = "ev_libs.net.mud_gmcp_room.wrongdir"
# seconds an auto-resume may wait for its first step. A core resume that starts no walk (already
# there, or no path) raises no event, so the claim ends here and the next walk is not counted as it
RESUME_CLAIM_TIMEOUT = 60.0
ACTION_WAKE = "wake"
ACTION_STAND = "stand"


@dataclass(frozen=True)
class NotReadyLine:
    """A line that says the character cannot move.

    ``action`` is the command that lets it move again (``wake`` or ``stand``), or None when the
    walk only stops. ``no_exit`` marks a line left to the reroute on an assumed continent step.
    """

    name: str
    regex: str
    reason: str
    action: str | None = None
    no_exit: bool = False


NOT_READY_LINES: tuple[NotReadyLine, ...] = (
    NotReadyLine("notready_locked", r"^The door is locked\.$", "a door is locked"),
    NotReadyLine(
        "notready_balance",
        r"^You are regaining balance and are unable to move\.$",
        "regaining balance",
    ),
    NotReadyLine("notready_drunk", r"^You fumble about drunkenly\.$", "too drunk to move"),
    NotReadyLine(
        "notready_standing", r"^You must be standing first\.$", "not standing", ACTION_STAND
    ),
    NotReadyLine(
        "notready_water",
        r"^You need to use a boat, fly, or swim underwater to go there\.$",
        "water ahead needs a boat, flying or swimming",
    ),
    NotReadyLine("notready_sitting", r"^You can't .* while sitting\.$", "sitting", ACTION_STAND),
    NotReadyLine("notready_asleep", r"^You dream about ", "asleep", ACTION_WAKE),
    NotReadyLine(
        "notready_noexit",
        r"^There is no exit in that direction\.$",
        "no exit that way",
        no_exit=True,
    ),
    NotReadyLine("notready_alas", GRID_REFUSAL_REGEX, "cannot go that way", no_exit=True),
)
WRONGDIR_LINE = NotReadyLine("wrongdir", "", "the MUD says the last move went the wrong way")
NOT_READY_BY_NAME: dict[str, NotReadyLine] = {line.name: line for line in NOT_READY_LINES}


def not_ready_message(reason: str, action: str | None, spent: bool) -> str:
    """Return the client message for a stop: what stopped it and what happens next."""
    if action is None:
        return f"Mapper: stopped, {reason}; #bp.client.mapper.resume continues"
    if spent:
        return (
            f"Mapper: stopped, {reason} again; not resuming twice, "
            "#bp.client.mapper.resume continues"
        )
    doing = "waking up" if action == ACTION_WAKE else "standing up"
    return f"Mapper: stopped, {reason}; {doing} and resuming"
