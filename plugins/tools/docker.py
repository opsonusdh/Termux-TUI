"""
Tool plugin for Docker.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Docker plugin."""
    metadata = ToolMetadata(
        id="docker",
        name="Docker",
        description="Container platform (via Docker Desktop or rootless)",
        category="Development",
        steps=[
            ToolStep(command="pkg install docker -y", description="Install Docker"),
            ToolStep(command="dockerd-rootless-setuptool.sh install", description="Setup rootless Docker"),
            ToolStep(command="echo 'export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock' >> ~/.bashrc", description="Configure Docker socket"),
        ],
        verify_command="docker --version",
        post_install_message="Run 'dockerd-rootless.sh' to start Docker daemon. Then use 'docker' commands.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()