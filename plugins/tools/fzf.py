"""
Tool plugin for fzf.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register fzf plugin."""
    metadata = ToolMetadata(
        id="fzf",
        name="fzf",
        description="Command-line fuzzy finder",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install fzf -y", description="Install fzf"),
        ],
        verify_command="fzf --version",
        post_install_message="fzf installed. Use Ctrl+R for history search, Ctrl+T for file search.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()