"""
Tool plugin for eza.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register eza plugin."""
    metadata = ToolMetadata(
        id="eza",
        name="eza",
        description="Modern ls replacement with colors and icons",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install eza -y", description="Install eza"),
        ],
        verify_command="eza --version",
        post_install_message="eza installed. Use 'eza' instead of 'ls'.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()