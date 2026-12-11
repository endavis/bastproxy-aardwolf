"""Show the character's stats from GMCP in one web client window, Statmon.

A port of the old ``aard_statmon_gmcp`` miniwindow: the stats, vitals, worth and current foe.
"""

# these are required
PLUGIN_NAME = "Aardwolf Statmon window"
PLUGIN_PURPOSE = "show the character's stats from GMCP in a web client window"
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
