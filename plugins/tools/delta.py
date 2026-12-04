"""
Tool plugin for delta.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register delta plugin."""
    metadata = ToolMetadata(
        id="delta",
        name="delta",
        description="Syntax-highlighting pager for git diffs",
        category="Development",
        steps=[
            ToolStep(command="pkg install git-delta -y", description="Install delta"),
        ],
        verify_command="delta --version",
        post_install_message="delta installed. Configure git to use delta: git config --global core.pager delta",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()