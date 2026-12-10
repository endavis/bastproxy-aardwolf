"""The `port-plugin` skill must keep its five steps and the wording that makes it work (#334).

Ports of the original plugins drifted from them because the spec was a summary, the tests came
from the same summary and nobody compared the port with the original. The steps are the control.
The skill is hand-mirrored (not in `SHARED_SKILLS`), so this test is what holds the Claude copy to
the shared one. Scoped to the agents a project actually wires, per `tests/agent_roster.py` (#690).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from agent_roster import agent_is_present

REPO_ROOT = Path(__file__).resolve().parents[1]

CLAUDE_COPY = REPO_ROOT / ".claude" / "skills" / "port-plugin" / "SKILL.md"
SHARED_SKILL = REPO_ROOT / ".agents" / "skills" / "port-plugin" / "SKILL.md"
RULE = REPO_ROOT / ".claude" / "rules" / "porting-parity.md"

STEPS: tuple[str, ...] = (
    "### Step 1: Read the original plugin file",
    "### Step 2: Build the parity table",
    "### Step 3: Take every difference to the owner",
    "### Step 4: Write one test per original branch",
    "### Step 5: Run an independent parity review before the PR",
)

# (step, label, substring) triples, each inside the step it belongs to.
CONTRACT: tuple[tuple[int, str, str], ...] = (
    (1, "the original itself, not a summary", "never only a summary"),
    (1, "helpers it calls", "helpers it calls"),
    (1, "dynamic SQL", "Dynamic SQL"),
    (1, "Lua truthiness", '`0` and `""` are truthy'),
    (2, "line references", "line references"),
    (3, "ask-first decision", "ask-first decision for the owner"),
    (3, "approved differences recorded", "Record each approved difference"),
    (3, "no unflagged improvements", 'unflagged "improvements"'),
    (4, "tests named after the branch", "named after the original branch"),
    (4, "MUD-shaped input", "real MUD output"),
    (5, "no summary for the reviewer", "no summary"),
    (5, "the list goes in the PR body", "Put the list in the PR body"),
    (5, "approved or fixed", "**approved**"),
)

# The skill refers to "the original plugin file" and never names where it lives.
PRIVATE_PATH_HINTS: tuple[str, ...] = ("/home/", "bastproxy-original", "~/", "C:\\")


def _bodies() -> list[tuple[str, Path]]:
    bodies: list[tuple[str, Path]] = []
    if agent_is_present("claude"):
        bodies.append(("claude", CLAUDE_COPY))
    if any(agent_is_present(a) for a in ("codex", "antigravity", "copilot")):
        bodies.append(("shared", SHARED_SKILL))
    return bodies


def _text(path: Path) -> str:
    """Return the body with wrapped lines joined, so a sentence that wraps still matches."""
    return re.sub(r"[ \t]*\n[ \t]*", " ", path.read_text(encoding="utf-8"))


def _step(text: str, number: int) -> str:
    """Return step *number* (1-based) of *text*, or an empty string when it is absent."""
    start = text.find(STEPS[number - 1])
    if start == -1:
        return ""
    end = text.find(STEPS[number]) if number < len(STEPS) else text.find("## Notes")
    return text[start : end if end != -1 else len(text)]


def test_a_body_exists_on_every_wired_surface() -> None:
    if not _bodies():
        pytest.skip("no AI agent is wired in this project")
    missing = [s for s, p in _bodies() if not p.is_file()]
    assert not missing, f"port-plugin is missing on: {missing}"


def test_steps_run_in_order() -> None:
    for surface, path in _bodies():
        text = path.read_text(encoding="utf-8")
        positions = [text.find(step) for step in STEPS]
        assert -1 not in positions, f"{surface} is missing a step: {positions}"
        assert positions == sorted(positions), f"{surface} steps are out of order"


def test_each_step_carries_its_contract() -> None:
    missing = []
    for surface, path in _bodies():
        text = _text(path)
        for number, label, needle in CONTRACT:
            if needle not in _step(text, number):
                missing.append(f"{surface}: Step {number} lacks the {label} ({needle!r})")
    assert not missing, "\n".join(missing)


def test_contract_scanner_detects_a_violation() -> None:
    assert _step("a body with no steps", 1) == ""


def test_the_skill_says_the_original_plugin_file_and_names_no_private_path() -> None:
    offenders = []
    for surface, path in _bodies():
        text = path.read_text(encoding="utf-8")
        if "the original plugin file" not in _text(path):
            offenders.append(f"{surface}: never says 'the original plugin file'")
        offenders += [
            f"{surface}: names a private path hint {hint!r}"
            for hint in PRIVATE_PATH_HINTS
            if hint in text
        ]
    assert not offenders, "\n".join(offenders)


def test_the_skill_points_at_the_rules_it_relies_on() -> None:
    for surface, path in _bodies():
        text = path.read_text(encoding="utf-8")
        assert "`porting-parity`" in text, surface
        assert "`verified-claims`" in text, surface


def test_frontmatter_names_the_skill_and_its_triggers() -> None:
    if not SHARED_SKILL.is_file():
        pytest.skip("shared skill not present")
    text = SHARED_SKILL.read_text(encoding="utf-8")
    match = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
    assert match is not None
    assert match.group(1) == "port-plugin"
    assert "porting a plugin" in match.group(2)


def test_claude_copy_matches_the_shared_source() -> None:
    if not (CLAUDE_COPY.is_file() and SHARED_SKILL.is_file()):
        pytest.skip("both copies are not present")
    assert CLAUDE_COPY.read_bytes() == SHARED_SKILL.read_bytes()


def test_the_rule_is_headed_by_the_skill() -> None:
    if not RULE.is_file():
        pytest.skip("claude rule not present")
    assert RULE.read_text(encoding="utf-8").splitlines()[0] == "Skill: port-plugin"
