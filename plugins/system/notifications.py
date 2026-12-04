"""
System command plugin for  Notifications.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Notifications plugin."""
    metadata = SystemCommandMetadata(
        id="notifications",
        name=" Notifications",
        description=" Notifications",
        command=r"""termux-notification-list""",
        json_output=True,
        timeout=8,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
