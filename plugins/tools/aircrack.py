"""
Tool plugin for Aircrack-ng.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Aircrack-ng plugin."""
    metadata = ToolMetadata(
        id="aircrack",
        name="Aircrack-ng",
        description="WiFi security auditing suite",
        category="Wireless",
        steps=[
            ToolStep(command="pkg install aircrack-ng -y", description="pkg install aircrack-ng -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
