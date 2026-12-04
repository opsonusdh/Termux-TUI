"""
Tool plugin for John the Ripper.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register John the Ripper plugin."""
    metadata = ToolMetadata(
        id="john",
        name="John the Ripper",
        description="Password hash cracker",
        category="Cracking",
        steps=[
            ToolStep(command="pkg install john -y", description="pkg install john -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
