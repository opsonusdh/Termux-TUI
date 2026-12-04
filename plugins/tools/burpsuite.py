"""
Tool plugin for Burp Suite.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Burp Suite plugin."""
    metadata = ToolMetadata(
        id="burpsuite",
        name="Burp Suite",
        description="Web application security testing framework",
        category="Exploitation",
        steps=[
            ToolStep(command="pkg install openjdk-17 wget -y", description="Install Java and wget"),
            ToolStep(
                command="wget 'https://portswigger.net/burp/releases/download?product=community&type=jar' -O $HOME/burpsuite.jar",
                description="Download Burp Suite Community Edition"
            ),
            ToolStep(command="echo 'java -jar $HOME/burpsuite.jar' > $PREFIX/bin/burpsuite && chmod +x $PREFIX/bin/burpsuite", description="Create launcher script"),
        ],
        verify_command="java -version",
        post_install_message="Run 'burpsuite' to start. Requires Java 17+.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()