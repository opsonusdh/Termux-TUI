"""
Tool plugin for NodeJS.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register NodeJS plugin."""
    metadata = ToolMetadata(
        id="nodejs",
        name="NodeJS",
        description="JavaScript runtime",
        category="Development",
        steps=[
            ToolStep(command="pkg install nodejs -y", description="pkg install nodejs -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
