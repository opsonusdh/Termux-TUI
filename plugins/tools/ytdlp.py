"""
Tool plugin for yt-dlp.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register yt-dlp plugin."""
    metadata = ToolMetadata(
        id="ytdlp",
        name="yt-dlp",
        description="Download from YouTube & 1000+ sites",
        category="Utilities",
        steps=[
            ToolStep(command="pip install yt-dlp --break-system-packages", description="pip install yt-dlp --break-system-packages"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
