"""
Tool plugin for Helm.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Helm plugin."""
    metadata = ToolMetadata(
        id="helm",
        name="Helm",
        description="Kubernetes package manager",
        category="Development",
        steps=[
            ToolStep(command="pkg install wget -y", description="Install wget"),
            ToolStep(
                command="wget https://get.helm.sh/helm-v3.13.0-linux-arm64.tar.gz -O /tmp/helm.tar.gz",
                description="Download Helm"
            ),
            ToolStep(command="tar -xzf /tmp/helm.tar.gz -C /tmp", description="Extract Helm"),
            ToolStep(command="mv /tmp/linux-arm64/helm $PREFIX/bin/helm", description="Install Helm"),
            ToolStep(command="chmod +x $PREFIX/bin/helm", description="Make executable"),
        ],
        verify_command="helm version",
        post_install_message="Helm installed. Run 'helm repo add' to add repositories.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()