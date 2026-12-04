"""
Tool plugin for bat.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register bat plugin."""
    metadata = ToolMetadata(
        id="bat",
        name="bat",
        description="cat clone with syntax highlighting and Git integration",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install bat -y", description="Install bat"),
        ],
        verify_command="bat --version",
        post_install_message="bat installed. Use 'bat file' instead of 'cat file'.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()