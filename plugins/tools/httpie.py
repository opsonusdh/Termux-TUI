"""
Tool plugin for HTTPie.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register HTTPie plugin."""
    metadata = ToolMetadata(
        id="httpie",
        name="HTTPie",
        description="User-friendly HTTP client",
        category="Development",
        steps=[
            ToolStep(command="pip install httpie --break-system-packages", description="Install HTTPie"),
        ],
        verify_command="http --version",
        post_install_message="HTTPie installed. Use 'http GET example.com' for requests.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()