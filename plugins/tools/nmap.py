"""
Tool plugin for Nmap.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Nmap plugin."""
    metadata = ToolMetadata(
        id="nmap",
        name="Nmap",
        description="Network scanner & port mapper",
        category="Reconnaissance",
        steps=[
            ToolStep(command="pkg install nmap -y", description="pkg install nmap -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
