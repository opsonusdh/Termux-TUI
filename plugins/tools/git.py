"""
Tool plugin for Git.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Git plugin."""
    metadata = ToolMetadata(
        id="git",
        name="Git",
        description="Version control system",
        category="Development",
        steps=[
            ToolStep(command="pkg install git -y", description="pkg install git -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
