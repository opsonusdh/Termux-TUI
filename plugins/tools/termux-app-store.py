"""
Tool plugin for Termux-App-Store.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Termux-App-Store plugin."""
    metadata = ToolMetadata(
        id="termux-app-store",
        name="Termux-App-Store",
        description="The first offline-first, source-based TUI package manager built natively for Termux.",
        category="Package Manager",
        steps=[
            ToolStep(command="pip install termux-app-store", description="pip install termux-app-store"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
