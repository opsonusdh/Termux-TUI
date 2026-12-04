"""
Tool plugin for Lazydocker.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Lazydocker plugin."""
    metadata = ToolMetadata(
        id="lazydocker",
        name="Lazydocker",
        description="Terminal UI for Docker and Docker Compose",
        category="Utilities",
        steps=[
            ToolStep(command="pkg install wget -y", description="Install wget"),
            ToolStep(
                command="wget https://github.com/jesseduffield/lazydocker/releases/download/v0.23.1/lazydocker_0.23.1_Linux_arm64.tar.gz -O /tmp/lazydocker.tar.gz",
                description="Download Lazydocker"
            ),
            ToolStep(command="tar -xzf /tmp/lazydocker.tar.gz -C /tmp", description="Extract"),
            ToolStep(command="mv /tmp/lazydocker $PREFIX/bin/lazydocker", description="Install"),
            ToolStep(command="chmod +x $PREFIX/bin/lazydocker", description="Make executable"),
        ],
        verify_command="lazydocker --version",
        post_install_message="Lazydocker installed. Run 'lazydocker' to start.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()