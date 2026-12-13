---
name: port-plugin
description: Use when porting a plugin from the original MUSHclient plugin set, or changing a port to match the original. Reads the original plugin file itself, builds a parity table of every original behaviour against the planned port, treats every difference as an ask-first decision for the owner, writes one test per original branch with MUD-shaped input, and runs an independent parity review before the PR.
---

# Port Plugin

Port an original plugin with its behaviour kept intact: the port matches the original unless the
owner has approved a difference. Past ports drifted and the drift surfaced only at the owner's live
check: a campaign location that was only an area went to the area's start room instead of the
most-killed room, because the summary missed the original's dynamically built SQL `WHERE`; another
port changed hole learning, the meaning of `-n` and dropped rules. A summary of the original is not
the original.

The plugin to port, or the port to change, comes from the user's request or the issue. If neither
names the original plugin file, ask before doing anything else. The `porting-parity` rule is the
short self-check for this skill, and the `verified-claims` rule applies to every statement you make
about what the original does.

## What a ported window is for

The point of a miniwindow is to use the plugin's functionality from the window. A ported window must
let the user do from the window everything the original window let them do: view, change settings,
add, remove, rename, pick and toggle. If a ported window only displays data while its actions move
to typed commands, it is not a port of the window.

An original window action (menu, dialog, click or input box) that the port does not offer from its
window is a gap by default. When core or the web client lacks the feature, the plan proposes adding
that feature first and names the core or web-client issues to file; it does not default to "make it
a command". Typed `#bp` commands are added alongside the window controls, never instead.

## Instructions

### Step 1: Read the original plugin file

Read the original plugin file itself, top to bottom, never only a summary of it, a doc about it or
an earlier port. Read the helpers it calls too, including functions from other files it loads.
Watch for the two places a summary loses behaviour:

- **Dynamic SQL and string building**: a `WHERE` clause, a command line or a pattern assembled in
  pieces, where each piece is added only under some condition. Write down every condition and
  every resulting shape.
- **Lua truthiness**: in Lua only `nil` and `false` are false, so `0` and `""` are truthy. A Python
  port that tests `if value:` treats them as false. Port each test by what it tests in the original.

### Step 2: Build the parity table

Put a table in the issue or the plan, one row per original behaviour or branch, with line
references into the original plugin file and the planned port behaviour:

| Original behaviour or branch | Original line(s) | Planned port behaviour | Where in the port | Class | Difference |
| :--- | :--- | :--- | :--- | :--- | :--- |

Include every trigger, alias, timer, option, error path and early return, not only the main path.
A row with no planned port behaviour is a difference: the port would drop it.

Inventory every user entry point of the original as rows too: each menu item, submenu, dialog or
input box, alias, hotspot or click, and keyboard shortcut, with its line references. Add a "Where
in the port" column saying where the user does the same thing, and a "Class" column (platform gap,
mechanism swap or behaviour choice, see Step 3). Mark any action the port's window cannot perform.

### Step 3: Take every difference to the owner

Any difference between the original and the port, whether changed, missing or added, is an
ask-first decision for the owner. Stop and ask with the specifics. Record each approved difference
in the table with the approval.

Class every difference by where the user acts:

- **Mechanism swap**: the same action from the same place. A window menu item stays a window menu
  item, a click stays a click, an alias becomes a `#bp` command.
- **Platform gap**: the action moves from the window to a typed command, or disappears, because
  core or the web client lacks a feature. This is also a behaviour change.
- **Behaviour choice**: any other difference the owner decides.

Ask one owner question per platform gap, stating the user-visible loss and offering "add it to core
or the web client first" as an option. Never bundle a gap into an accept-all. Mechanism swaps may be
batched in one question. Make no unflagged "improvements": a cleaner design, a fixed typo in
a pattern, a rule that looks dead or a safer default is still a difference.

### Step 4: Write one test per original branch

Each row of the table gets a test named after the original branch it covers. Shape the inputs like
real MUD output, as the original receives it, not like the values your summary or your port's own
code would produce. A test built from the same summary the port was built from repeats the
summary's mistakes. Include the Lua-truthiness and dynamic-string cases from Step 1 by name.

### Step 5: Run an independent parity review before the PR

Before opening the PR, start a separate agent and give it only the original plugin file and the
port, with no summary, no parity table and no list of what to look for. Ask it to list every
behavioural difference. You then check its list against the entry-point inventory from Step 2:
every entry point with no same-place equivalent must appear. Put the list in the PR body, with the
entry points that have no same-place equivalent (gaps) listed apart from other differences, each
item marked **approved** (it is in the
table with the owner's approval) or **fixed** (with the commit). An item that is neither is an
unflagged difference: stop and ask.

## Notes

- Never put the original plugin's location in an issue, PR, test or commit. Refer to "the original
  plugin file".
- Write scratch files to `tmp/agents/<agent>/` with the issue number in the name, and delete them
  when the task is done.
