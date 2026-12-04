"""
System command plugin for  Public IP.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Public IP plugin."""
    metadata = SystemCommandMetadata(
        id="ip",
        name=" Public IP",
        description=" Public IP",
        command=r"""curl -s --max-time 8 https://ipinfo.io || curl -s --max-time 8 ifconfig.me""",
        json_output=False,
        timeout=12,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
