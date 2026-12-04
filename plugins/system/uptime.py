"""
System command plugin for ⏱ Uptime.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register ⏱ Uptime plugin."""
    metadata = SystemCommandMetadata(
        id="uptime",
        name="⏱ Uptime",
        description="⏱ Uptime",
        command=r"""uptime && echo '' && free -h""",
        json_output=False,
        timeout=5,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
