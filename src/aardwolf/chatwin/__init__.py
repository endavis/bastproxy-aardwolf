"""Keep the chats of Aardwolf in tabs of a web client window."""

# these are required
PLUGIN_NAME = "Aardwolf Channels window"
PLUGIN_PURPOSE = "show the channels and other chats in a window with tabs"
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
    "plugins.aardwolf.chatecho",
]
