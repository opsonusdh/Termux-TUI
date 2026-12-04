"""
Base plugin classes for Termux-TUI.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable
from enum import Enum


class PluginType(Enum):
    TOOL = "tool"
    APP = "app"
    SYSTEM_COMMAND = "system_command"


@dataclass
class PluginMetadata:
    """Metadata for a plugin."""
    id: str
    name: str
    description: str
    version: str = "1.0.0"
    author: str = ""
    category: str = ""
    plugin_type: PluginType = PluginType.TOOL
    dependencies: List[str] = field(default_factory=list)
    enabled: bool = True
    config: Dict[str, Any] = field(default_factory=dict)


class Plugin(ABC):
    """Base class for all plugins."""
    
    def __init__(self, metadata: PluginMetadata):
        self.metadata = metadata
        self._enabled = metadata.enabled
    
    @property
    def id(self) -> str:
        return self.metadata.id
    
    @property
    def name(self) -> str:
        return self.metadata.name
    
    @property
    def description(self) -> str:
        return self.metadata.description
    
    @property
    def enabled(self) -> bool:
        return self._enabled
    
    def enable(self) -> None:
        self._enabled = True
    
    def disable(self) -> None:
        self._enabled = False
    
    @abstractmethod
    def initialize(self, app_context: Any) -> bool:
        """Initialize the plugin with application context. Returns True on success."""
        pass
    
    @abstractmethod
    def cleanup(self) -> None:
        """Cleanup resources when plugin is unloaded."""
        pass


# Package installs on a phone routinely take several minutes (pkg install openjdk-17,
# metasploit, rust ...). The old 30 s default killed them mid-install, which also
# left dpkg half-configured. 30 minutes is a safety net against hangs only.
DEFAULT_STEP_TIMEOUT = 1800


@dataclass
class ToolStep:
    """A single installation step for a tool."""
    command: str
    description: str = ""
    timeout: int = DEFAULT_STEP_TIMEOUT
    shell: bool = True
    cwd: Optional[str] = None
    env: Optional[Dict[str, str]] = None


@dataclass
class ToolMetadata(PluginMetadata):
    """Metadata for a tool plugin."""
    plugin_type: PluginType = PluginType.TOOL
    steps: List[ToolStep] = field(default_factory=list)
    post_install_message: str = ""
    verify_command: Optional[str] = None


class ToolPlugin(Plugin):
    """Plugin for installable tools."""
    
    def __init__(self, metadata: ToolMetadata):
        super().__init__(metadata)
        self._steps = metadata.steps
        self._verify_command = metadata.verify_command
    
    @property
    def steps(self) -> List[ToolStep]:
        return self._steps
    
    @property
    def verify_command(self) -> Optional[str]:
        return self._verify_command
    
    def initialize(self, app_context: Any) -> bool:
        return True
    
    def cleanup(self) -> None:
        pass
    
    def get_install_steps(self) -> List[Dict[str, Any]]:
        """Get install steps as dicts for UI."""
        return [
            {
                "command": step.command,
                "description": step.description or step.command,
                "timeout": step.timeout,
                "shell": step.shell,
                "cwd": step.cwd,
                "env": step.env,
            }
            for step in self._steps
        ]


@dataclass
class AppMetadata(PluginMetadata):
    """Metadata for an app plugin."""
    plugin_type: PluginType = PluginType.APP
    screen_class: Optional[str] = None  # Fully qualified class name
    icon: str = ""
    shortcut: Optional[str] = None
    requires_permissions: List[str] = field(default_factory=list)


class AppPlugin(Plugin):
    """Plugin for built-in applications."""
    
    def __init__(self, metadata: AppMetadata):
        super().__init__(metadata)
        self._screen_class_name = metadata.screen_class
        self._screen_class = None
        self._icon = metadata.icon
        self._shortcut = metadata.shortcut
    
    @property
    def icon(self) -> str:
        return self._icon
    
    @property
    def shortcut(self) -> Optional[str]:
        return self._shortcut
    
    @property
    def screen_class_name(self) -> Optional[str]:
        return self._screen_class_name
    
    def set_screen_class(self, cls: type) -> None:
        self._screen_class = cls
    
    def get_screen_class(self) -> Optional[type]:
        return self._screen_class
    
    def initialize(self, app_context: Any) -> bool:
        return True
    
    def cleanup(self) -> None:
        pass


@dataclass
class SystemCommandMetadata(PluginMetadata):
    """Metadata for a system command plugin."""
    plugin_type: PluginType = PluginType.SYSTEM_COMMAND
    command: str = ""
    json_output: bool = False
    timeout: int = 15
    special_handler: Optional[str] = None  # Name of special handler function
    parser: Optional[str] = None  # Name of parser function
    requires_root: bool = False


class SystemCommandPlugin(Plugin):
    """Plugin for system information commands."""
    
    def __init__(self, metadata: SystemCommandMetadata):
        super().__init__(metadata)
        self._command = metadata.command
        self._json_output = metadata.json_output
        self._timeout = metadata.timeout
        self._special_handler = metadata.special_handler
        self._parser = metadata.parser
        self._requires_root = metadata.requires_root
    
    @property
    def command(self) -> str:
        return self._command
    
    @property
    def json_output(self) -> bool:
        return self._json_output
    
    @property
    def timeout(self) -> int:
        return self._timeout
    
    @property
    def special_handler(self) -> Optional[str]:
        return self._special_handler
    
    @property
    def parser(self) -> Optional[str]:
        return self._parser
    
    @property
    def requires_root(self) -> bool:
        return self._requires_root
    
    def initialize(self, app_context: Any) -> bool:
        return True
    
    def cleanup(self) -> None:
        pass