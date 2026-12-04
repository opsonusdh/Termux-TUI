"""
Tool plugin for ripgrep.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register ripgrep plugin."""
    metadata = ToolMetadata(
        id="ripgrep",
        name="ripgrep (rg)",
        description="Fast recursive search tool",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install ripgrep -y", description="Install ripgrep"),
        ],
        verify_command="rg --version",
        post_install_message="ripgrep installed. Use 'rg pattern' for fast searching.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()