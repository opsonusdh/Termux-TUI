"""
Plugin system for Termux-TUI.
Provides base classes and management for tools, apps, and system commands.
"""

from .base import Plugin, ToolPlugin, AppPlugin, SystemCommandPlugin, PluginType
from .manager import PluginManager

__all__ = [
    "Plugin",
    "ToolPlugin",
    "AppPlugin",
    "SystemCommandPlugin",
    "PluginType",
    "PluginManager",
]