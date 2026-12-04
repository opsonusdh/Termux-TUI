"""
System command plugin for GPU Info.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register GPU Info plugin."""
    metadata = SystemCommandMetadata(
        id="gpu",
        name="\uf11b GPU Info",
        description="Display GPU information",
        command=r"""{ cat /proc/gpuinfo; cat /sys/class/drm/card*/device/uevent; cat /sys/class/kgsl/kgsl-3d0/gpu_model; } 2>/dev/null | head -30 | grep . || echo 'GPU info not available (Android restricts most GPU nodes)'""",
        json_output=False,
        timeout=10,
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
