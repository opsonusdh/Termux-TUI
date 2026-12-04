"""
Tool plugin for Ansible.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register Ansible plugin."""
    metadata = ToolMetadata(
        id="ansible",
        name="Ansible",
        description="IT automation and configuration management",
        category="Development",
        steps=[
            ToolStep(command="pip install ansible --break-system-packages", description="Install Ansible via pip"),
        ],
        verify_command="ansible --version",
        post_install_message="Ansible installed. Create inventory and playbooks to get started.",
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()