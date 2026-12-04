import json
import os

# Read the original constants.py to extract TOOLS
import sys
sys.path.insert(0, '/data/data/com.termux/files/home/Termux-AI/Termux-TUI/utils')
from constants import TOOLS

# Map categories to more standard names
CATEGORY_MAP = {
    "Reverse Eng": "Reverse Engineering",
    "Exploitation": "Exploitation",
    "Recon": "Reconnaissance",
    "Cracking": "Cracking",
    "Utilities": "Utilities",
    "Dev": "Development",
    "Wireless": "Wireless",
    "Networking": "Networking",
    "Package Manager": "Package Manager",
}

tools_dir = "/data/data/com.termux/files/home/Termux-AI/Termux-TUI/plugins/tools"
os.makedirs(tools_dir, exist_ok=True)

for tool in TOOLS:
    tool_id = tool["id"]
    name = tool["name"]
    desc = tool["desc"]
    cat = CATEGORY_MAP.get(tool["cat"], tool["cat"])
    
    # Build steps
    steps = []
    for step in tool["steps"]:
        if isinstance(step, str):
            steps.append(f'            ToolStep(command="{step}", description="{step}"),')
        else:
            cmd = step.get("command", "")
            desc_step = step.get("description", cmd)
            timeout = step.get("timeout", 30)
            shell = step.get("shell", True)
            steps.append(f'            ToolStep(command="{cmd}", description="{desc_step}", timeout={timeout}, shell={shell}),')
    
    steps_str = "\n".join(steps)
    
    plugin_code = f'''"""
Tool plugin for {name}.
"""

from plugins.base import ToolPlugin, ToolMetadata, ToolStep


def register_plugin() -> ToolPlugin:
    """Register {name} plugin."""
    metadata = ToolMetadata(
        id="{tool_id}",
        name="{name}",
        description="{desc}",
        category="{cat}",
        steps=[
{steps_str}
        ],
        verify_command=None,
    )
    return ToolPlugin(metadata)


PLUGIN = register_plugin()
'''
    
    file_path = os.path.join(tools_dir, f"{tool_id}.py")
    with open(file_path, 'w') as f:
        f.write(plugin_code)
    
    print(f"Created {file_path}")

print("Done creating tool plugins!")
