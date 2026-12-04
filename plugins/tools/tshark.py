"""
Tool plugin for TShark.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register TShark plugin."""
    metadata = ToolMetadata(
        id="tshark",
        name="TShark",
        description="Network packet analyzer",
        category="Reconnaissance",
        steps=[
            ToolStep(command="pkg install tshark -y", description="pkg install tshark -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
