"""
System command plugin for  Telephony.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  Telephony plugin."""
    metadata = SystemCommandMetadata(
        id="device",
        name=" Telephony",
        description=" Telephony",
        command=r"""termux-telephony-deviceinfo""",
        json_output=True,
        timeout=8,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
