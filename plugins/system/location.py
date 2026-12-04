"""
System command plugin for  Location.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Location plugin."""
    metadata = SystemCommandMetadata(
        id="location",
        name=" Location",
        description=" Location",
        command=r"""termux-location -p network -r once""",
        json_output=True,
        timeout=20,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
