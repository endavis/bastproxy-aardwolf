"""Track whether noexp is on and turn it on after a level and off when a campaign is taken."""

# these are required
PLUGIN_NAME = "Aardwolf Noexp"
PLUGIN_PURPOSE = "track noexp and optionally toggle it around levels and campaigns"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.settings",
    "plugins.core.triggers",
]
