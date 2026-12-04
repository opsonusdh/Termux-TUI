"""
System command plugin for  WiFi Scan.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  WiFi Scan plugin."""
    metadata = SystemCommandMetadata(
        id="wifiscan",
        name=" WiFi Scan",
        description=" WiFi Scan",
        command=r"""termux-wifi-enable true; sleep 2; termux-wifi-scaninfo""",
        json_output=True,
        timeout=20,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
