"""
System command plugin for Kubernetes Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Kubernetes Info plugin."""
    metadata = SystemCommandMetadata(
        id="kubernetes",
        name="☸ Kubernetes",
        description="Display Kubernetes cluster info",
        command=r"""if command -v kubectl >/dev/null 2>&1; then kubectl version --client 2>&1 | head -5; echo '---'; kubectl get nodes 2>&1 | head -20; echo '---'; kubectl get pods --all-namespaces 2>&1 | head -20; else echo 'kubectl not installed (install it from the Tools tab)'; fi""",
        json_output=False,
        timeout=15,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
