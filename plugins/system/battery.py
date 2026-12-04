"""
System command plugin for  Battery.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Battery plugin."""
    metadata = SystemCommandMetadata(
        id="battery",
        name=" Battery",
        description=" Battery",
        command=r"""termux-battery-status""",
        json_output=True,
        timeout=8,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
