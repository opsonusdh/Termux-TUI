"""
System command plugin for Memory Details.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Memory Details plugin."""
    metadata = SystemCommandMetadata(
        id="memdetail",
        name="\uf080 Memory Details",
        description="Display detailed memory information",
        command="cat /proc/meminfo",
        json_output=False,
        timeout=8,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()