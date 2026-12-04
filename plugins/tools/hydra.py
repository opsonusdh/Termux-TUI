"""
Tool plugin for Hydra.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Hydra plugin."""
    metadata = ToolMetadata(
        id="hydra",
        name="Hydra",
        description="Fast network login cracker",
        category="Cracking",
        steps=[
            ToolStep(command="pkg install hydra -y", description="pkg install hydra -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
