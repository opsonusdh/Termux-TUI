"""
Tool plugin for SQLMap.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register SQLMap plugin."""
    metadata = ToolMetadata(
        id="sqlmap",
        name="SQLMap",
        description="Automatic SQL injection tool",
        category="Exploitation",
        steps=[
            ToolStep(command="pkg install sqlmap -y", description="pkg install sqlmap -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
