"""
System command plugin for ⚡ Processes.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register ⚡ Processes plugin."""
    metadata = SystemCommandMetadata(
        id="procs",
        name="⚡ Processes",
        description="⚡ Processes",
        command=r"""ps -eo pid,pcpu,pmem,comm --sort=-pcpu 2>/dev/null | head -20 || ps -A | head -20""",
        json_output=False,
        timeout=8,

    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
