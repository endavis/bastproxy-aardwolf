"""Hunt a mob automatically, or find its room with the hunt trick."""

# these are required
PLUGIN_NAME = "Aardwolf Hunt"
PLUGIN_PURPOSE = "auto hunt a mob, or find its room with the hunt trick"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.triggers",
    "plugins.core.settings",
    "plugins.core.commands",
    "plugins.aardwolf.connect",
]
