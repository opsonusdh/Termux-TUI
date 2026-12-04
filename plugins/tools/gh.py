"""
Tool plugin for GitHub CLI.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register GitHub CLI plugin."""
    metadata = ToolMetadata(
        id="gh",
        name="GitHub CLI (gh)",
        description="GitHub command-line interface",
        category="Development",
        steps=[
            ToolStep(command="pkg install gh -y", description="Install GitHub CLI"),
        ],
        verify_command="gh --version",
        post_install_message="GitHub CLI installed. Run 'gh auth login' to authenticate.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()