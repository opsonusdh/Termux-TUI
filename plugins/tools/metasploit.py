"""
Tool plugin for Metasploit.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Metasploit plugin."""
    metadata = ToolMetadata(
        id="metasploit",
        name="Metasploit",
        description="Full penetration testing framework",
        category="Exploitation",
        steps=[
            ToolStep(command="pkg install unstable-repo -y", description="pkg install unstable-repo -y"),
            ToolStep(command="pkg install metasploit -y", description="pkg install metasploit -y"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
