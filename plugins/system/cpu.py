"""
System command plugin for CPU Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register CPU Info plugin."""
    metadata = SystemCommandMetadata(
        id="cpu",
        name="\uf108 CPU Info",
        description="Display CPU information and usage",
        # ARM phones label fields differently from x86 (Hardware, CPU part, BogoMIPS ...),
        # so match case-insensitively and de-duplicate the per-core repeats.
        command=r"""echo "Cores online: $(nproc 2>/dev/null || echo '?')"; grep -iE '^(processor|model name|hardware|cpu architecture|cpu implementer|cpu part|cpu mhz|cache size|bogomips)' /proc/cpuinfo | awk '!seen[$0]++' | head -40""",
        json_output=False,
        timeout=10,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
