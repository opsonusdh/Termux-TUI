"""
System command plugin for  WiFi Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  WiFi Info plugin."""
    metadata = SystemCommandMetadata(
        id="wifi",
        name=" WiFi Info",
        description=" WiFi Info",
        command=r"""termux-wifi-connectioninfo""",
        json_output=True,
        timeout=10,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
