"""
System command plugin for  Camera.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Camera plugin."""
    metadata = SystemCommandMetadata(
        id="camera",
        name=" Camera",
        description=" Camera",
        command=r"""termux-camera-info""",
        json_output=True,
        timeout=8,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
