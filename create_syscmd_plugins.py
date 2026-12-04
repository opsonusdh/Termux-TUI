import os
import sys
sys.path.insert(0, '/data/data/com.termux/files/home/Termux-AI/Termux-TUI/utils')
from constants import SYSTEM_CMDS

syscmd_dir = "/data/data/com.termux/files/home/Termux-AI/Termux-TUI/plugins/system"
os.makedirs(syscmd_dir, exist_ok=True)

for cmd in SYSTEM_CMDS:
    cmd_id = cmd["id"]
    name = cmd["name"]
    command = cmd.get("cmd", "")
    json_output = cmd.get("json", False)
    timeout = cmd.get("timeout", 15)
    special = cmd.get("special")
    
    special_line = f'        special_handler="{special}",' if special else ""
    
    plugin_code = f'''"""
System command plugin for {name}.
"""

from plugins.base import SystemCommandPlugin, SystemCommandMetadata


def register_plugin() -> SystemCommandPlugin:
    """Register {name} plugin."""
    metadata = SystemCommandMetadata(
        id="{cmd_id}",
        name="{name}",
        description="{name}",
        command=r"""{command}""",
        json_output={str(json_output).lower()},
        timeout={timeout},
{special_line}
    )
    return SystemCommandPlugin(metadata)


PLUGIN = register_plugin()
'''
    
    file_path = os.path.join(syscmd_dir, f"{cmd_id}.py")
    with open(file_path, 'w') as f:
        f.write(plugin_code)
    
    print(f"Created {file_path}")

print("Done creating system command plugins!")
