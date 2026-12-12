"""Hide chats from the main output while a capture plugin shows them, and mute players."""

# these are required
PLUGIN_NAME = "Aardwolf Chat Echo"
PLUGIN_PURPOSE = "control whether chats are hidden from the main output, and mute players"
PLUGIN_AUTHOR = "Bast"
PLUGIN_VERSION = 1

PLUGIN_REQUIRED = False
PLUGIN_DEPENDENCIES = [
    "plugins.core.events",
    "plugins.core.triggers",
    "plugins.core.commands",
    "plugins.core.colors",
    "plugins.core.web",
]
