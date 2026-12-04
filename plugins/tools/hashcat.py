"""
Tool plugin for Hashcat.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Hashcat plugin."""
    metadata = ToolMetadata(
        id="hashcat",
        name="Hashcat",
        description="GPU-based hash cracker",
        category="Cracking",
        steps=[
            ToolStep(command="pkg install hashcat -y", description="pkg install hashcat -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
