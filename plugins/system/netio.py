"""
System command plugin for Network I/O.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Network I/O plugin."""
    metadata = SystemCommandMetadata(
        id="netio",
        name="\uf012 Network I/O",
        description="Display network interface statistics",
        command="cat /proc/net/dev | tail -n +3 | awk '{print $1 \" \" $2 \" \" $10}' | column -t",
        json_output=False,
        timeout=8,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()