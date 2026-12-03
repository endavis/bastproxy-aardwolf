"""Show the minimap in a web client window."""

# these are required
PLUGIN_NAME = "Aardwolf Minimap"
PLUGIN_PURPOSE = "show the minimap in a web client window"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.triggers",
    "plugins.core.settings",
    "plugins.core.colors",
    "plugins.core.web",
    "plugins.aardwolf.a102",
]
