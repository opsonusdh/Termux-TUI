"""
Tool plugin for OpenSSH.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register OpenSSH plugin."""
    metadata = ToolMetadata(
        id="openssh",
        name="OpenSSH",
        description="SSH client & server",
        category="Networking",
        steps=[
            ToolStep(command="pkg install openssh -y", description="pkg install openssh -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
