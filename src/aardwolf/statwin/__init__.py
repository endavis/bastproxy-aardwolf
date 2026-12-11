"""Show the character's stats and its recent quests, campaigns, global quests and kills in a window.

A port of the Stats miniwindow of the old ``miniwin_stats`` plugin: six tabs in one web client
window, Stats from GMCP and the other five from the statdb database.
"""

# these are required
PLUGIN_NAME = "Aardwolf Stats window"
PLUGIN_PURPOSE = "show the character's stats and its recent events in a web client window"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.settings",
    "plugins.core.commands",
    "plugins.core.colors",
    "plugins.core.web",
    "plugins.aardwolf.connect",
]
