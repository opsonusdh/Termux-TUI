"""
Tool plugin for Glow.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Glow plugin."""
    metadata = ToolMetadata(
        id="glow",
        name="Glow",
        description="Terminal markdown renderer",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install wget -y", description="Install wget"),
            ToolStep(
                command="wget https://github.com/charmbracelet/glow/releases/download/v1.5.1/glow_1.5.1_linux_arm64.tar.gz -O /tmp/glow.tar.gz",
                description="Download Glow"
            ),
            ToolStep(command="tar -xzf /tmp/glow.tar.gz -C /tmp", description="Extract"),
            ToolStep(command="mv /tmp/glow $PREFIX/bin/glow", description="Install"),
            ToolStep(command="chmod +x $PREFIX/bin/glow", description="Make executable"),
        ],
        verify_command="glow --version",
        post_install_message="Glow installed. Run 'glow README.md' to render markdown.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()