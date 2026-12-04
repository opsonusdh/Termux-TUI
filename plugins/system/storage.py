"""
System command plugin for  Storage.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Storage plugin."""
    metadata = SystemCommandMetadata(
        id="storage",
        name=" Storage",
        description=" Storage",
        command=r"""df -h /data /sdcard 2>/dev/null || df -h /data""",
        json_output=False,
        timeout=6,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
