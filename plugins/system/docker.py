"""
System command plugin for Docker Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Docker Info plugin."""
    metadata = SystemCommandMetadata(
        id="docker-info",
        name="\uf21a Docker",
        description="Display Docker version and container info",
        command="docker version 2>/dev/null && echo '---' && docker ps -a 2>/dev/null | head -20 || echo 'Docker not running'",
        json_output=False,
        timeout=15,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()