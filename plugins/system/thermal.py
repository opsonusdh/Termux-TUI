"""
System command plugin for Thermal Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register Thermal Info plugin."""
    metadata = SystemCommandMetadata(
        id="thermal",
        name="\uf2c7 Thermal",
        description="Display thermal zones and temperatures",
        command=r"""found=0; for f in /sys/class/thermal/thermal_zone*/temp; do [ -r "$f" ] || continue; t=$(cat "$f" 2>/dev/null); [ -n "$t" ] || continue; d=$(dirname "$f"); ty=$(cat "$d/type" 2>/dev/null); printf '%s (%s): %d.%03d°C\n' "$(basename "$d")" "$ty" $((t/1000)) $((t%1000)); found=1; done; [ "$found" = 1 ] || echo 'Thermal info not available'""",
        json_output=False,
        timeout=8,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
