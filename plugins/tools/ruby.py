"""
Tool plugin for Ruby.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Ruby plugin."""
    metadata = ToolMetadata(
        id="ruby",
        name="Ruby",
        description="Dynamic scripting language",
        category="Development",
        steps=[
            ToolStep(command="pkg install ruby -y", description="pkg install ruby -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
