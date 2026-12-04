"""
System command plugin for  Connections.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Connections plugin."""
    metadata = SystemCommandMetadata(
        id="netstat",
        name=" Connections",
        description=" Connections",
        command=r"""ss -tn 2>/dev/null | head -20 || cat /proc/net/tcp6 2>/dev/null | awk 'NR>1{print $3}' | head -15""",
        json_output=False,
        timeout=8,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
