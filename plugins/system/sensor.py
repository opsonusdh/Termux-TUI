"""
System command plugin for  Sensors.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Sensors plugin."""
    metadata = SystemCommandMetadata(
        id="sensor",
        name=" Sensors",
        description=" Sensors",
        command=r"""termux-sensor -a -n 1 -d 500""",
        json_output=True,
        timeout=15,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
