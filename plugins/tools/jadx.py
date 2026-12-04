"""
Tool plugin for JADX.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register JADX plugin."""
    metadata = ToolMetadata(
        id="jadx",
        name="JADX",
        description="Decompile APK to Java source",
        category="Reverse Engineering",
        steps=[
            ToolStep(command="pkg install wget unzip -y", description="pkg install wget unzip -y"),
            ToolStep(command="wget https://github.com/skylot/jadx/releases/download/v1.5.0/jadx-1.5.0.zip -O /tmp/jadx.zip", description="wget https://github.com/skylot/jadx/releases/download/v1.5.0/jadx-1.5.0.zip -O /tmp/jadx.zip"),
            ToolStep(command="mkdir -p $HOME/jadx && unzip -o /tmp/jadx.zip -d $HOME/jadx", description="mkdir -p $HOME/jadx && unzip -o /tmp/jadx.zip -d $HOME/jadx"),
            ToolStep(command="chmod +x $HOME/jadx/bin/jadx", description="chmod +x $HOME/jadx/bin/jadx"),
            ToolStep(command="ln -sf $HOME/jadx/bin/jadx $PREFIX/bin/jadx", description="ln -sf $HOME/jadx/bin/jadx $PREFIX/bin/jadx"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
