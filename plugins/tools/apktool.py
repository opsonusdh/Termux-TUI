"""
Tool plugin for APKTool.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register APKTool plugin."""
    metadata = ToolMetadata(
        id="apktool",
        name="APKTool",
        description="Decompile & recompile Android APKs",
        category="Reverse Engineering",
        steps=[
            ToolStep(command="pkg install wget -y", description="pkg install wget -y"),
            ToolStep(command="wget https://raw.githubusercontent.com/iBotPeaches/Apktool/master/scripts/linux/apktool -O $PREFIX/bin/apktool", description="wget https://raw.githubusercontent.com/iBotPeaches/Apktool/master/scripts/linux/apktool -O $PREFIX/bin/apktool"),
            ToolStep(command="wget https://bitbucket.org/iBotPeaches/apktool/downloads/apktool_2.9.3.jar -O $PREFIX/bin/apktool.jar", description="wget https://bitbucket.org/iBotPeaches/apktool/downloads/apktool_2.9.3.jar -O $PREFIX/bin/apktool.jar"),
            ToolStep(command="chmod +x $PREFIX/bin/apktool", description="chmod +x $PREFIX/bin/apktool"),
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
