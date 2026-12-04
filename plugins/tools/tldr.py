"""
Tool plugin for tldr.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register tldr plugin."""
    metadata = ToolMetadata(
        id="tldr",
        name="tldr",
        description="Simplified man pages with examples",
        category="Utilities",
        steps=[
            ToolStep(command="pip install tldr --break-system-packages", description="Install tldr"),
        ],
        verify_command="tldr --version",
        post_install_message="tldr installed. Run 'tldr command' for quick examples.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()