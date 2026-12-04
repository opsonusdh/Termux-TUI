"""
Tool plugin for FFmpeg.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register FFmpeg plugin."""
    metadata = ToolMetadata(
        id="ffmpeg",
        name="FFmpeg",
        description="Video & audio converter",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install ffmpeg -y", description="pkg install ffmpeg -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
