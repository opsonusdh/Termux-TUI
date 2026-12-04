"""
Tool plugin for Golang.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Golang plugin."""
    metadata = ToolMetadata(
        id="golang",
        name="Golang",
        description="Go programming language",
        category="Development",
        steps=[
            ToolStep(command="pkg install golang -y", description="pkg install golang -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
