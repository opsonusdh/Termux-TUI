"""
Tool plugin for Terraform.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Terraform plugin."""
    metadata = ToolMetadata(
        id="terraform",
        name="Terraform",
        description="Infrastructure as Code tool",
        category="Development",
        steps=[
            ToolStep(command="pkg install wget unzip -y", description="Install dependencies"),
            ToolStep(
                command="wget https://releases.hashicorp.com/terraform/1.8.0/terraform_1.8.0_linux_arm64.zip -O /tmp/terraform.zip",
                description="Download Terraform"
            ),
            ToolStep(command="unzip -o /tmp/terraform.zip -d $PREFIX/bin", description="Install Terraform"),
            ToolStep(command="chmod +x $PREFIX/bin/terraform", description="Make executable"),
        ],
        verify_command="terraform version",
        post_install_message="Terraform installed. Run 'terraform init' in your project directory.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()