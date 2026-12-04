"""
Tool plugin for Tor.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Tor plugin."""
    metadata = ToolMetadata(
        id="tor",
        name="Tor",
        description="Anonymous network routing",
        category="Networking",
        steps=[
            ToolStep(command="pkg install tor -y", description="pkg install tor -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
