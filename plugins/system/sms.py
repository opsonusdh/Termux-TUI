"""
System command plugin for  SMS Inbox.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register  SMS Inbox plugin."""
    metadata = SystemCommandMetadata(
        id="sms",
        name=" SMS Inbox",
        description=" SMS Inbox",
        command=r"""termux-sms-list -l 10""",
        json_output=True,
        timeout=12,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
