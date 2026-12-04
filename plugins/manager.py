"""
Plugin manager for Termux-TUI.
Handles loading, unloading, and managing plugins.
"""

import os
import sys
import json
import importlib
import importlib.util
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Type
from dataclasses import asdict

from .base import (
    Plugin, PluginType, PluginMetadata, ToolPlugin, AppPlugin, SystemCommandPlugin,
    ToolMetadata, AppMetadata, SystemCommandMetadata, ToolStep, DEFAULT_STEP_TIMEOUT
)


class PluginManager:
    """Manages all plugins for the application."""
    
    def __init__(self, app_context: Any, plugin_dirs: Optional[List[str]] = None):
        self.app_context = app_context
        self.plugin_dirs = plugin_dirs or []
        self._plugins: Dict[str, Plugin] = {}
        self._tools: Dict[str, ToolPlugin] = {}
        self._apps: Dict[str, AppPlugin] = {}
        self._system_commands: Dict[str, SystemCommandPlugin] = {}
        self._loaded_modules: Set[str] = set()
        self._special_handlers: Dict[str, Callable] = {}
        self._parsers: Dict[str, Callable] = {}
        
        # Default plugin directories
        base_dir = Path(__file__).parent.parent
        self.plugin_dirs = [
            str(base_dir / "plugins" / "tools"),
            str(base_dir / "plugins" / "apps"),
            str(base_dir / "plugins" / "system"),
        ] + self.plugin_dirs
    
    def register_special_handler(self, name: str, handler: Callable) -> None:
        """Register a special handler function for system commands."""
        self._special_handlers[name] = handler
    
    def register_parser(self, name: str, parser: Callable) -> None:
        """Register a parser function for system commands."""
        self._parsers[name] = parser
    
    def get_special_handler(self, name: str) -> Optional[Callable]:
        return self._special_handlers.get(name)
    
    def get_parser(self, name: str) -> Optional[Callable]:
        return self._parsers.get(name)
    
    def load_all_plugins(self) -> None:
        """Load all plugins from plugin directories."""
        for plugin_dir in self.plugin_dirs:
            self._load_plugins_from_dir(plugin_dir)
        
        # Initialize all loaded plugins
        for plugin in self._plugins.values():
            if plugin.enabled:
                try:
                    plugin.initialize(self.app_context)
                except Exception as e:
                    print(f"Failed to initialize plugin {plugin.id}: {e}")
                    plugin.disable()
    
    def _load_plugins_from_dir(self, plugin_dir: str) -> None:
        """Load plugins from a directory."""
        path = Path(plugin_dir)
        if not path.exists():
            return
        
        # Look for Python files and JSON plugin definitions
        for file_path in path.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            self._load_python_plugin(file_path)
        
        for file_path in path.glob("*.json"):
            self._load_json_plugin(file_path)
    
    def _load_python_plugin(self, file_path: Path) -> None:
        """Load a plugin from a Python file."""
        module_name = f"tui_plugins_{file_path.parent.name}_{file_path.stem}"
        if module_name in self._loaded_modules:
            return
        
        try:
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
                self._loaded_modules.add(module_name)
                
                # Look for plugin classes or registration functions
                if hasattr(module, "register_plugin"):
                    plugin = module.register_plugin()
                    if plugin:
                        self._register_plugin(plugin)
                elif hasattr(module, "PLUGIN"):
                    self._register_plugin(module.PLUGIN)
                elif hasattr(module, "get_plugins"):
                    for plugin in module.get_plugins():
                        self._register_plugin(plugin)
        except Exception as e:
            print(f"Error loading plugin from {file_path}: {e}")
    
    def _load_json_plugin(self, file_path: Path) -> None:
        """Load a plugin from a JSON definition file."""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            plugin_type = data.get("plugin_type", "tool")
            
            if plugin_type == "tool":
                metadata = ToolMetadata(
                    id=data["id"],
                    name=data["name"],
                    description=data.get("description", ""),
                    version=data.get("version", "1.0.0"),
                    author=data.get("author", ""),
                    category=data.get("category", ""),
                    enabled=data.get("enabled", True),
                    config=data.get("config", {}),
                    steps=[
                        ToolStep(
                            command=step["command"],
                            description=step.get("description", ""),
                            timeout=step.get("timeout", DEFAULT_STEP_TIMEOUT),
                            shell=step.get("shell", True),
                            cwd=step.get("cwd"),
                            env=step.get("env"),
                        )
                        for step in data.get("steps", [])
                    ],
                    post_install_message=data.get("post_install_message", ""),
                    verify_command=data.get("verify_command"),
                )
                plugin = ToolPlugin(metadata)
            
            elif plugin_type == "app":
                metadata = AppMetadata(
                    id=data["id"],
                    name=data["name"],
                    description=data.get("description", ""),
                    version=data.get("version", "1.0.0"),
                    author=data.get("author", ""),
                    category=data.get("category", ""),
                    enabled=data.get("enabled", True),
                    config=data.get("config", {}),
                    screen_class=data.get("screen_class"),
                    icon=data.get("icon", ""),
                    shortcut=data.get("shortcut"),
                    requires_permissions=data.get("requires_permissions", []),
                )
                plugin = AppPlugin(metadata)
            
            elif plugin_type == "system_command":
                metadata = SystemCommandMetadata(
                    id=data["id"],
                    name=data["name"],
                    description=data.get("description", ""),
                    version=data.get("version", "1.0.0"),
                    author=data.get("author", ""),
                    category=data.get("category", ""),
                    enabled=data.get("enabled", True),
                    config=data.get("config", {}),
                    command=data.get("command", ""),
                    json_output=data.get("json_output", False),
                    timeout=data.get("timeout", 15),
                    special_handler=data.get("special_handler"),
                    parser=data.get("parser"),
                    requires_root=data.get("requires_root", False),
                )
                plugin = SystemCommandPlugin(metadata)
            
            else:
                return
            
            self._register_plugin(plugin)
            
        except Exception as e:
            print(f"Error loading JSON plugin from {file_path}: {e}")
    
    def _register_plugin(self, plugin: Plugin) -> None:
        """Register a plugin in the appropriate collection."""
        if plugin.id in self._plugins:
            print(f"Plugin id '{plugin.id}' already registered by another plugin, skipping the duplicate")
            return
        
        self._plugins[plugin.id] = plugin
        
        if isinstance(plugin, ToolPlugin):
            self._tools[plugin.id] = plugin
        elif isinstance(plugin, AppPlugin):
            self._apps[plugin.id] = plugin
        elif isinstance(plugin, SystemCommandPlugin):
            self._system_commands[plugin.id] = plugin
    
    def unload_plugin(self, plugin_id: str) -> bool:
        """Unload a plugin by ID."""
        plugin = self._plugins.pop(plugin_id, None)
        if not plugin:
            return False
        
        plugin.cleanup()
        
        if isinstance(plugin, ToolPlugin):
            self._tools.pop(plugin_id, None)
        elif isinstance(plugin, AppPlugin):
            self._apps.pop(plugin_id, None)
        elif isinstance(plugin, SystemCommandPlugin):
            self._system_commands.pop(plugin_id, None)
        
        return True
    
    def enable_plugin(self, plugin_id: str) -> bool:
        """Enable a plugin."""
        plugin = self._plugins.get(plugin_id)
        if not plugin:
            return False
        plugin.enable()
        return plugin.initialize(self.app_context)
    
    def disable_plugin(self, plugin_id: str) -> bool:
        """Disable a plugin."""
        plugin = self._plugins.get(plugin_id)
        if not plugin:
            return False
        plugin.disable()
        plugin.cleanup()
        return True
    
    def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        return self._plugins.get(plugin_id)
    
    def get_tool(self, tool_id: str) -> Optional[ToolPlugin]:
        return self._tools.get(tool_id)
    
    def get_app(self, app_id: str) -> Optional[AppPlugin]:
        return self._apps.get(app_id)
    
    def get_system_command(self, cmd_id: str) -> Optional[SystemCommandPlugin]:
        return self._system_commands.get(cmd_id)
    
    def get_all_tools(self, include_disabled: bool = False) -> List[ToolPlugin]:
        if include_disabled:
            return list(self._tools.values())
        return [p for p in self._tools.values() if p.enabled]
    
    def get_all_apps(self, include_disabled: bool = False) -> List[AppPlugin]:
        if include_disabled:
            return list(self._apps.values())
        return [p for p in self._apps.values() if p.enabled]
    
    def get_all_system_commands(self, include_disabled: bool = False) -> List[SystemCommandPlugin]:
        if include_disabled:
            return list(self._system_commands.values())
        return [p for p in self._system_commands.values() if p.enabled]
    
    def get_tools_by_category(self, category: str) -> List[ToolPlugin]:
        return [p for p in self._tools.values() if p.enabled and p.metadata.category == category]
    
    def get_categories(self) -> List[str]:
        categories = set()
        for plugin in self._tools.values():
            if plugin.enabled and plugin.metadata.category:
                categories.add(plugin.metadata.category)
        return sorted(categories)
    
    def save_plugin_config(self, config_path: str) -> None:
        """Save plugin configuration (enabled/disabled state)."""
        config = {
            plugin_id: {
                "enabled": plugin.enabled,
                "config": plugin.metadata.config,
            }
            for plugin_id, plugin in self._plugins.items()
        }
        try:
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Error saving plugin config: {e}")
    
    def load_plugin_config(self, config_path: str) -> None:
        """Load plugin configuration."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            for plugin_id, data in config.items():
                plugin = self._plugins.get(plugin_id)
                if plugin:
                    plugin._enabled = data.get("enabled", True)
                    plugin.metadata.config = data.get("config", {})
        except Exception as e:
            print(f"Error loading plugin config: {e}")
    
    def create_tool_plugin(self, tool_data: Dict[str, Any]) -> ToolPlugin:
        """Create a tool plugin from a dictionary (for backward compatibility)."""
        steps = [
            ToolStep(
                command=step if isinstance(step, str) else step["command"],
                description=step.get("description", "") if isinstance(step, dict) else "",
                timeout=step.get("timeout", DEFAULT_STEP_TIMEOUT) if isinstance(step, dict) else DEFAULT_STEP_TIMEOUT,
                shell=step.get("shell", True) if isinstance(step, dict) else True,
            )
            for step in tool_data.get("steps", [])
        ]
        
        metadata = ToolMetadata(
            id=tool_data["id"],
            name=tool_data["name"],
            description=tool_data.get("desc", ""),
            category=tool_data.get("cat", ""),
            steps=steps,
        )
        return ToolPlugin(metadata)
    
    def create_system_command_plugin(self, cmd_data: Dict[str, Any]) -> SystemCommandPlugin:
        """Create a system command plugin from a dictionary (for backward compatibility)."""
        metadata = SystemCommandMetadata(
            id=cmd_data["id"],
            name=cmd_data["name"],
            command=cmd_data.get("cmd", ""),
            json_output=cmd_data.get("json", False),
            timeout=cmd_data.get("timeout", 15),
            special_handler=cmd_data.get("special"),
        )
        return SystemCommandPlugin(metadata)