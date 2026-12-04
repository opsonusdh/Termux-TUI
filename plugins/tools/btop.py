"""
Tool plugin for btop.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register btop plugin."""
    metadata = ToolMetadata(
        id="btop",
        name="btop",
        description="Modern resource monitor (htop alternative)",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install btop -y", description="Install btop"),
        ],
        verify_command="btop --version",
        post_install_message="btop installed. Run 'btop' for interactive resource monitoring.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()