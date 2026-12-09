"""Set up a character when it is first active: track a skill with dtrack and create a group."""

# these are required
PLUGIN_NAME = "Aardwolf Setupchar"
PLUGIN_PURPOSE = "track a skill with dtrack and create a private group when the character is active"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.settings",
    "plugins.aardwolf.connect",
]
