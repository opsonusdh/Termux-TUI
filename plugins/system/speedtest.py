"""
System command plugin for  Speedtest.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Speedtest plugin."""
    metadata = SystemCommandMetadata(
        id="speedtest",
        name=" Speedtest",
        description=" Speedtest",
        command=r"""speedtest-cli""",
        json_output=False,
        timeout=15,
        special_handler="speedtest",
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
