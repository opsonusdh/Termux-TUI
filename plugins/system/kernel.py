"""
System command plugin for Kernel Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Kernel Info plugin."""
    metadata = SystemCommandMetadata(
        id="kernel",
        name="\uf17c Kernel Info",
        description="Display kernel version and configuration",
        command="uname -a && echo '---' && cat /proc/version && echo '---' && zcat /proc/config.gz 2>/dev/null | head -30 || cat /boot/config-* 2>/dev/null | head -30 || echo 'Kernel config not accessible'",
        json_output=False,
        timeout=10,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()