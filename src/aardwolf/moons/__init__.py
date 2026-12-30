"""Track the three moons of Aardwolf and show their timers in a web client window."""

# these are required
PLUGIN_NAME = "Aardwolf Moons"
PLUGIN_PURPOSE = "track the moons and show their timers in a web client window"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.triggers",
    "plugins.core.settings",
    "plugins.core.commands",
    "plugins.core.colors",
    "plugins.core.web",
    "plugins.aardwolf.connect",
    "plugins.aardwolf.iceage",
]
