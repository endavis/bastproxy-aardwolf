"""Show the quest, campaign and global quest in one tabbed web client window.

A Status tab is always first; the Quest, CP and GQ tabs open only while that activity is on.
"""

# these are required
PLUGIN_NAME = "Aardwolf Events window"
PLUGIN_PURPOSE = "show the quest, campaign and global quest as tabs of one web client window"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.settings",
    "plugins.core.timers",
    "plugins.core.web",
    "plugins.aardwolf.quest",
    "plugins.aardwolf.cp",
    "plugins.aardwolf.gq",
]
