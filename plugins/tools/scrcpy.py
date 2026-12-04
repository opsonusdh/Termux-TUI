"""
Tool plugin for Scrcpy.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Scrcpy plugin."""
    metadata = ToolMetadata(
        id="scrcpy",
        name="Scrcpy",
        description="Mirror & control Android via ADB",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install scrcpy -y", description="pkg install scrcpy -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
