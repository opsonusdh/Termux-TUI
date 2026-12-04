"""
Tool plugin for fd.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register fd plugin."""
    metadata = ToolMetadata(
        id="fd",
        name="fd",
        description="Fast, user-friendly find alternative",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install fd -y", description="Install fd"),
        ],
        verify_command="fd --version",
        post_install_message="fd installed. Use 'fd pattern' for fast file finding.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()