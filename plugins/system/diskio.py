"""
System command plugin for Disk I/O.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Disk I/O plugin."""
    metadata = SystemCommandMetadata(
        id="diskio",
        name="\uf0c7 Disk I/O",
        description="Display disk I/O statistics",
        command="cat /proc/diskstats 2>/dev/null | awk '{print $3 \" \" $4 \" \" $8}' | column -t || iostat -x 1 1 2>/dev/null || echo 'Disk I/O stats not available'",
        json_output=False,
        timeout=10,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()