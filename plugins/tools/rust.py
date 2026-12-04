"""
Tool plugin for Rust.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Rust plugin."""
    metadata = ToolMetadata(
        id="rust",
        name="Rust",
        description="Systems programming language",
        category="Development",
        steps=[
            ToolStep(command="pkg install rust -y", description="pkg install rust -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
