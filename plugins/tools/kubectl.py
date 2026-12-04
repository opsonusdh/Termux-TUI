"""
Tool plugin for kubectl.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register kubectl plugin."""
    metadata = ToolMetadata(
        id="kubectl",
        name="kubectl",
        description="Kubernetes command-line tool",
        category="Development",
        steps=[
            ToolStep(command="pkg install wget -y", description="Install wget"),
            ToolStep(
                command="wget https://dl.k8s.io/release/v1.28.0/bin/linux/arm64/kubectl -O $PREFIX/bin/kubectl",
                description="Download kubectl"
            ),
            ToolStep(command="chmod +x $PREFIX/bin/kubectl", description="Make executable"),
        ],
        verify_command="kubectl version --client",
        post_install_message="kubectl installed. Configure with 'kubectl config' commands.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()