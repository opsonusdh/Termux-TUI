#!/usr/bin/env python3
"""
Termux-TUI - Enhanced Terminal User Interface for Termux
Main application entry point with plugin system.
"""

import os
import sys
import json
import subprocess
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from textual.app import App, ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Header, Footer, Button, Static, RichLog, Log, Input,
    TabbedContent, TabPane, Tree
)
from textual.containers import Horizontal, Vertical, VerticalScroll, Grid
from textual import work
from textual.command import Provider, Hit, Hits, DiscoveryHit
from functools import partial
from rich.text import Text
from datetime import datetime

# Import plugin system
from plugins import PluginManager, PluginType
from plugins.base import ToolPlugin, AppPlugin, SystemCommandPlugin, DEFAULT_STEP_TIMEOUT

# Import constants and helpers
from utils.themes import THEMES, THEME_NAMES, build_custom_theme
from utils.constants import (
    SPLASH, CSS_SPLASH_SCREEN, CSS_MAIN, BASIC_COMMANDS,
    setup_font, restore_font, CONFIG_PATH, VERSION
)
from utils.helpers import (
    strip_ansi, get_recent_programs, get_battery, get_memory,
    run_speedtest, flatten_json, load_config, save_config, plain
)

# Import existing app screens (backward compatibility)
from utils.apps.dialer import DialerScreen
from utils.apps.file_manager import FileBrowserScreen
from utils.apps.music_player import MusicPlayerScreen
from utils.apps.ytmp3 import YTmp3Screen
from utils.apps.github_repo_finder import RepoExploreScreen
from utils.apps.browser import BrowserScreen


class SplashScreen(Screen):
    """Splash screen shown on startup while background checks run."""

    CSS = CSS_SPLASH_SCREEN

    def compose(self) -> ComposeResult:
        yield Static(SPLASH, id="splash-art")

    def on_mount(self):
        self.run_diagnosis()
        # Safety net: whatever a given device does with the checks below
        # (missing termux-api, a permission dialog that never resolves,
        # anything else), never let this screen block the app for more
        # than a few seconds.
        self.set_timer(6, self._close_once)

    def _run_check(self, cmd, *args, input_text=None, timeout=2):
        try:
            subprocess.run(
                [cmd, *args],
                input=input_text,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except (OSError, subprocess.SubprocessError, subprocess.TimeoutExpired):
            pass

    @work(thread=True)
    def run_diagnosis(self):
        """Run initial Termux permission checks in parallel."""
        import threading

        checks = [
            ("termux-setup-storage", {"input_text": "y\n", "timeout": 2}),
            ("termux-call-log", {"timeout": 2}),
            ("termux-contact-list", {"timeout": 2}),
            ("termux-telephony-cellinfo", {"timeout": 2}),
        ]

        threads = []
        try:
            for cmd, kwargs in checks:
                t = threading.Thread(
                    target=self._run_check,
                    args=(cmd,),
                    kwargs=kwargs,
                    daemon=True,
                )
                t.start()
                threads.append(t)

            # Do not let a broken/unavailable Termux API command block startup.
            for t in threads:
                t.join(timeout=3)
        finally:
            # Always attempt to close, even if something above raised --
            # the on_mount timer is a second, independent safety net either way.
            self.app.call_from_thread(self._close_once)

    def _close_once(self):
        """Remove the splash screen and reveal the dashboard."""
        if getattr(self, "_splash_dismissed", False):
            return
        self._splash_dismissed = True
        self.app.pop_screen()


class ThemeCommand(Provider):
    """Command provider for theme switching."""
    
    _themes = [
        ("Theme: Jarvis (Default)", "jarvis"),
        ("Theme: Dark", "dark"),
        ("Theme: Light", "light"),
        ("Theme: Dracula", "dracula"),
        ("Theme: Nord", "nord"),
        ("Theme: Solarized Dark", "solarized-dark"),
        ("Theme: Gruvbox", "gruvbox"),
        ("Theme: Monokai", "monokai"),
    ]
    
    async def discover(self) -> Hits:
        for label, key in self._themes:
            yield DiscoveryHit(
                display=label,
                command=partial(self.app.set_theme, key),
                help="Switch colour palette",
            )
    
    async def search(self, query: str) -> Hits:
        for label, key in self._themes:
            if query.lower() in label.lower():
                yield Hit(
                    score=1.0,
                    match_display=label,
                    command=partial(self.app.set_theme, key),
                    text=label,
                    help="Switch colour palette",
                )


class ToolCommand(Provider):
    """Command provider for tool installation."""
    
    def __init__(self, plugin_manager: PluginManager, screen=None):
        self.plugin_manager = plugin_manager
        super().__init__(screen)
    
    async def discover(self) -> Hits:
        for tool in self.plugin_manager.get_all_tools():
            yield DiscoveryHit(
                display=f"Install: {tool.name} ({tool.metadata.category})",
                command=partial(self.app.install_tool_by_id, tool.id),
                help=tool.description,
            )
    
    async def search(self, query: str) -> Hits:
        query_lower = query.lower()
        for tool in self.plugin_manager.get_all_tools():
            if (query_lower in tool.name.lower() or 
                query_lower in tool.description.lower() or
                query_lower in tool.metadata.category.lower()):
                yield Hit(
                    score=1.0,
                    match_display=f"Install: {tool.name} ({tool.metadata.category})",
                    command=partial(self.app.install_tool_by_id, tool.id),
                    text=tool.name,
                    help=tool.description,
                )


class AppCommand(Provider):
    """Command provider for launching apps."""
    
    def __init__(self, plugin_manager: PluginManager, screen=None):
        self.plugin_manager = plugin_manager
        super().__init__(screen)
    
    async def discover(self) -> Hits:
        for app in self.plugin_manager.get_all_apps():
            yield DiscoveryHit(
                display=f"Open: {app.name} ({app.icon})",
                command=partial(self.app.launch_app_by_id, app.id),
                help=app.description,
            )
    
    async def search(self, query: str) -> Hits:
        query_lower = query.lower()
        for app in self.plugin_manager.get_all_apps():
            if (query_lower in app.name.lower() or 
                query_lower in app.description.lower()):
                yield Hit(
                    score=1.0,
                    match_display=f"Open: {app.name} ({app.icon})",
                    command=partial(self.app.launch_app_by_id, app.id),
                    text=app.name,
                    help=app.description,
                )


class SystemCommandProvider(Provider):
    """Command provider for system commands."""
    
    def __init__(self, plugin_manager: PluginManager, screen=None):
        self.plugin_manager = plugin_manager
        super().__init__(screen)
    
    async def discover(self) -> Hits:
        for cmd in self.plugin_manager.get_all_system_commands():
            yield DiscoveryHit(
                display=f"Run: {cmd.name}",
                command=partial(self.app.run_system_command_by_id, cmd.id),
                help=cmd.description,
            )
    
    async def search(self, query: str) -> Hits:
        query_lower = query.lower()
        for cmd in self.plugin_manager.get_all_system_commands():
            if query_lower in cmd.name.lower():
                yield Hit(
                    score=1.0,
                    match_display=f"Run: {cmd.name}",
                    command=partial(self.app.run_system_command_by_id, cmd.id),
                    text=cmd.name,
                    help=cmd.description,
                )


class TermuxDashboard(App):
    """Main Termux-TUI application with plugin system."""
    
    COMMANDS = App.COMMANDS | {ThemeCommand}
    ENABLE_COMMAND_PALETTE = False
    

    BINDINGS = [
        ("ctrl+t", "theme_switcher", "Theme Switcher"),
        ("ctrl+r", "refresh_all", "Refresh All"),
        ("ctrl+q", "quit", "Quit"),
        ("f1", "help", "Help"),
    ]

    # UI state
    _tick_count = 0
    _cached_batt = "..."
    _cached_mem = "..."
    _alert_blink = False
    _plugin_manager = None
    _config = None
    
    CSS = CSS_MAIN
    
    def __init__(self):
        super().__init__()
        self._config = load_config()
        self._plugin_manager = PluginManager(self)
        
        # Register all themes -- colors live in utils/themes.py, one place,
        # rather than being hand-added as CSS classes per screen.
        for theme in THEMES:
            self.register_theme(theme)

        # A theme made in the Theme Customizer is stored as plain colours in the
        # config file; turn it back into a real Theme so "custom" can be selected.
        custom_colors = self._config.get("custom_colors")
        if isinstance(custom_colors, dict) and custom_colors:
            try:
                self.register_theme(build_custom_theme(custom_colors))
            except Exception:
                pass  # a corrupt custom theme must never stop the app from starting
        
        # Register special handlers and parsers
        self._plugin_manager.register_special_handler("speedtest", self._handle_speedtest)
        self._plugin_manager.register_parser("json", self._parse_json)
        
        # Load all plugins (and re-apply which ones the user switched off last time)
        self._plugin_manager.load_all_plugins()
        self._apply_saved_plugin_state()
    
    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent():
            # HOME TAB
            with TabPane("\uf015 Home", id="tab-home"):
                with Vertical():
                    with Horizontal(id="info-row"):
                        with Vertical(id="sys-info-box"):
                            yield Static("", id="sys-info")
                        yield Static("\U000f199f Loading weather...", id="weather")
                    with Horizontal(id="recent"):
                        for prog in get_recent_programs():
                            # Short label for display, FULL command kept in `name`
                            # (the old code re-ran the 18-character truncated label).
                            shown = prog if len(prog) <= 18 else prog[:17] + "…"
                            yield Button(plain(shown), name=prog, classes="recent-btn")
                    with Horizontal(id="action-row"):
                        yield Button("\uf1b2 Update", id="update-btn", variant="success")
                        yield Button("⬇ Install", id="install-btn", variant="primary")
                    yield Input(placeholder="Package name...", id="pkg-input")
                    yield Input(placeholder="$ Enter any command...", id="cmd-input")
                    yield Log(id="log-view")
            
            # PACKAGES / TOOLS TAB
            with TabPane("\uf1b2 Tools", id="tab-tools"):
                with Vertical():
                    with VerticalScroll(id="pkg-scroll"):
                        # Tools will be populated dynamically
                        yield Static("Loading tools...", id="tools-loading")
                    yield RichLog(id="pkg-log", markup=True)
            
            # SYSTEM TAB
            with TabPane("⚙ System", id="tab-system"):
                with Vertical():
                    with VerticalScroll(id="sys-scroll"):
                        yield Static("Loading system commands...", id="sys-loading")
                    yield RichLog(id="sys-log", markup=True)
            
            # APPS TAB
            with TabPane("\uf11b Apps", id="tab-apps"):
                with Grid(id="apps-grid"):
                    yield Static("Loading apps...", id="apps-loading")
            
            # PLUGINS TAB (NEW)
            with TabPane("\uf1e6 Plugins", id="tab-plugins"):
                with Vertical():
                    with Horizontal(id="plugin-toolbar"):
                        yield Button("\uf021 Reload", id="plugin-reload-btn", variant="primary")
                        yield Button("⚙ Config", id="plugin-config-btn")
                    yield Tree("Plugins", id="plugin-tree")
                    yield RichLog(id="plugin-log", markup=True)
        
        yield Footer()
    
    async def on_mount(self):
        self.push_screen(SplashScreen())

        self.fetch_weather()
        self.set_interval(2, self.tick_sysinfo)  # Update every 2 seconds
        # A saved theme that no longer exists (e.g. "custom" after its colours were removed)
        # must fall back to Jarvis instead of leaving Textual's default theme active.
        saved_theme = self._config.get("theme", "jarvis")
        self.set_theme(saved_theme if (saved_theme in THEME_NAMES or saved_theme in self.available_themes) else "jarvis")
        
        # Populate dynamic tabs after mount
        await self.populate_tools_tab()
        await self.populate_system_tab()
        await self.populate_apps_tab()
        self.populate_plugins_tab()

    async def populate_tools_tab(self):
        """Populate the tools tab with plugin tools."""
        scroll = self.query_one("#pkg-scroll", VerticalScroll)
        await scroll.remove_children()
        
        tools = self._plugin_manager.get_all_tools()
        categories = self._plugin_manager.get_categories()
        
        new_children = []
        for category in categories:
            # Category header
            new_children.append(Static(f"[bold]{category}[/bold]", classes="tool-category"))
            
            cat_tools = self._plugin_manager.get_tools_by_category(category)
            for tool in cat_tools:
                cs = self._get_category_style(category)
                # Rich Text, not a markup string: "[Utilities]" is literal text here and
                # tool names/descriptions can never be misread as style tags.
                title = Text()
                title.append(f"[{category}]", style=cs)
                title.append("  ")
                title.append(tool.name, style="bold cyan")
                card = Horizontal(
                    Vertical(
                        Static(title, classes="tool-name"),
                        Static(Text(tool.description), classes="tool-desc"),
                        classes="tool-info",
                    ),
                    Button("▸ INSTALL", id=f"tool-{tool.id}", classes="install-btn"),
                    classes="tool-card",
                )
                new_children.append(card)
        
        if new_children:
            await scroll.mount(*new_children)
        
        # Remove loading message
        try:
            self.query_one("#tools-loading", Static).remove()
        except:
            pass
    
    def _get_category_style(self, category: str) -> str:
        from utils.constants import CAT_STYLE
        return CAT_STYLE.get(category, "white")
    
    async def populate_system_tab(self):
        """Populate the system tab with plugin commands."""
        scroll = self.query_one("#sys-scroll", VerticalScroll)
        await scroll.remove_children()
        
        cmds = self._plugin_manager.get_all_system_commands()
        
        # Group by category
        categories = {}
        for cmd in cmds:
            cat = cmd.metadata.category or "General"
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(cmd)
        
        new_children = []
        for category, cat_cmds in categories.items():
            new_children.append(Static(f"[bold]{category}[/bold]", classes="tool-category"))
            rows = [cat_cmds[i:i+3] for i in range(0, len(cat_cmds), 3)]
            for row in rows:
                row_widget = Horizontal(
                    *[
                        Button(cmd.name, id=f"syscmd-{cmd.id}", classes="sys-btn")
                        for cmd in row
                    ],
                    classes="sys-row",
                )
                new_children.append(row_widget)
        
        if new_children:
            await scroll.mount(*new_children)
        
        try:
            self.query_one("#sys-loading", Static).remove()
        except:
            pass
    
    async def populate_apps_tab(self):
        """Populate the apps tab with plugin apps."""
        grid = self.query_one("#apps-grid", Grid)
        await grid.remove_children()
        
        apps = self._plugin_manager.get_all_apps()
        
        # Built-in apps (always available)
        builtin_apps = [
            ("\uf07b File Browser", "app-files", "File Browser"),
            ("\uf001 Music Player", "app-music", "Music Player"),
            ("\uf095 Dialer", "app-dialer", "Dialer"),
            ("\u25b6 YTmp3", "app-ytmp3", "YTmp3"),
            ("\uf0ac GitHub", "app-github", "GitHub Repo Finder"),
            ("\uf0ac Browser", "app-browser", "Browser"),
        ]
        
        new_children = [
            Button(label, id=btn_id, classes="apps")
            for label, btn_id, app_name in builtin_apps
        ]
        
        # Plugin apps
        new_children.extend(
            Button(f"{app.icon} {app.name}", id=f"plugin-app-{app.id}", classes="apps")
            for app in apps
        )
        
        if new_children:
            await grid.mount(*new_children)
        
        try:
            self.query_one("#apps-loading", Static).remove()
        except:
            pass
    
    def populate_plugins_tab(self):
        """Populate the plugins management tab."""
        tree = self.query_one("#plugin-tree", Tree)
        tree.show_root = False
        tree.clear()
        
        # Tools
        tools_node = tree.root.add("\uf1b2 Tools", expand=True)
        for tool in self._plugin_manager.get_all_tools(include_disabled=True):
            status = "●" if tool.enabled else "○"
            tools_node.add_leaf(f"{status} {tool.name} ({tool.metadata.category})", 
                              data={"type": "tool", "id": tool.id})
        
        # Apps
        apps_node = tree.root.add("\uf11b Apps", expand=True)
        for app in self._plugin_manager.get_all_apps(include_disabled=True):
            status = "●" if app.enabled else "○"
            apps_node.add_leaf(f"{status} {app.icon} {app.name}", 
                              data={"type": "app", "id": app.id})
        
        # System Commands
        sys_node = tree.root.add("⚙ System Commands", expand=True)
        for cmd in self._plugin_manager.get_all_system_commands(include_disabled=True):
            status = "●" if cmd.enabled else "○"
            sys_node.add_leaf(f"{status} {cmd.name}", 
                              data={"type": "system", "id": cmd.id})
        
        self._log_plugin("Plugin system loaded. Click items to toggle.")
    
    def show_tab(self, tab_id: str) -> None:
        """Switch the main tab so an action's output is visible."""
        try:
            self.screen_stack[0].query_one(TabbedContent).active = tab_id
        except Exception:
            pass

    def _log_plugin(self, message: str):
        log = self.query_one("#plugin-log", RichLog)
        log.write(message)
    
    def set_theme(self, key: str):
        """Set application theme."""
        # Native Textual theme system -- restyles anything referencing
        # $primary/$background/etc. across all registered themes (the 8 built-in
        # ones plus "custom" when the Theme Customizer has made one).
        known = key in THEME_NAMES or key in getattr(self, "available_themes", {})
        if known:
            self.theme = key

        # Back-compat: the original screens (Dialer, Music Player, File
        # Manager, Browser, YTmp3) key their dark/light colors off
        # these classes directly.
        for k in ["dark", "light"]:
            self.remove_class(f"theme-{k}")
        if key in ("dark", "light"):
            self.add_class(f"theme-{key}")

        for screen in list(self.screen_stack):
            try:
                for k in ["dark", "light"]:
                    screen.remove_class(f"theme-{k}")
                if key in ("dark", "light"):
                    screen.add_class(f"theme-{key}")
            except Exception:
                pass

        if known:
            # Re-read the file first: other screens (Theme Customizer) write keys such
            # as custom_colors, and saving our stale in-memory copy used to erase them.
            cfg = load_config()
            if cfg.get("theme") != key:
                cfg["theme"] = key
                save_config(cfg)
            self._config = cfg

    @work(thread=True)
    def tick_sysinfo(self):
        """Update system info periodically."""
        self._tick_count += 1
        time_str = datetime.now().strftime("%H:%M:%S")
        
        # Battery + memory every 5 seconds (every 2.5 ticks at 2s interval)
        if self._tick_count % 3 == 1:  # ~every 6 seconds
            self._cached_batt = get_battery()
            self._cached_mem = get_memory()
        
        # Update display
        text = (
            f"[ {time_str} ]\n\n"
            f"PWR  ▸ {self._cached_batt}\n\n"
            f"MEM  ▸ {self._cached_mem}\n\n"
        )
        try:
            self.call_from_thread(self.screen_stack[0].query_one("#sys-info", Static).update, text)
        except Exception:
            pass
        
        # Alert pulse for low battery/high temp
        if self._tick_count % 5 == 0:
            try:
                pct = int(self._cached_batt.split('%')[0].strip()) if "%" in self._cached_batt else 100
            except (ValueError, IndexError):
                pct = 100
            try:
                temp = float(self._cached_batt.split('°C')[0].split("")[1].strip()) if "" in self._cached_batt else 0
            except (ValueError, IndexError):
                temp = 0
            def set_alert(on: bool):
                try:
                    box = self.screen_stack[0].query_one("#sys-info-box")
                    self.call_from_thread(box.add_class if on else box.remove_class, "alert")
                except Exception:
                    pass  # main screen not available (shutting down)

            if pct < 20 or temp >= 40:
                self._alert_blink = not self._alert_blink
                set_alert(self._alert_blink)
            else:
                set_alert(False)

    @work(thread=True)
    def fetch_weather(self):
        """Fetch weather information."""
        try:
            r = subprocess.run(
                ['curl', '-s', '--max-time', '8', 'wttr.in/?0'],
                capture_output=True, text=True
            )
            weather = strip_ansi(r.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            weather = "Weather unavailable"
        try:
            self.call_from_thread(self.screen_stack[0].query_one("#weather", Static).update, weather)
        except Exception:
            pass
    
    async def on_button_pressed(self, event: Button.Pressed):
        bid = str(event.button.id)
        
        # Home tab buttons
        if bid == "update-btn":
            self.run_home_cmd(["pkg", "update", "-y"], "\uf1b2 Running update...")
        elif bid == "install-btn":
            inp = self.query_one("#pkg-input", Input)
            inp.display = True
            inp.focus()
        elif "recent-btn" in event.button.classes:
            self.run_home_shell(event.button.name or str(event.button.label))
        elif bid.startswith("tool-"):
            tool_id = bid[5:]
            self.install_tool_by_id(tool_id)
        elif bid.startswith("syscmd-"):
            cmd_id = bid[7:]
            self.run_system_command_by_id(cmd_id)
        elif bid.startswith("plugin-app-"):
            app_id = bid[11:]
            self.launch_app_by_id(app_id)
        elif bid == "app-music":
            self.push_screen(MusicPlayerScreen())
        elif bid == "app-files":
            self.push_screen(FileBrowserScreen())
        elif bid == "app-dialer":
            self.push_screen(DialerScreen())
        elif bid == "app-ytmp3":
            self.push_screen(YTmp3Screen())
        elif bid == "app-github":
            self.push_screen(RepoExploreScreen())
        elif bid == "app-browser":
            self.push_screen(BrowserScreen())
        elif bid == "plugin-reload-btn":
            await self.reload_plugins()
        elif bid == "plugin-config-btn":
            self.show_plugin_config()
    
    def on_tree_node_selected(self, event):
        """Handle plugin tree selection (toggle a plugin on/off)."""
        node_data = event.node.data
        if node_data:
            plugin_id = node_data.get("id")
            plugin = self._plugin_manager.get_plugin(plugin_id)
            if plugin:
                if plugin.enabled:
                    self._plugin_manager.disable_plugin(plugin_id)
                    self._log_plugin(f"○ Disabled: {plugin.name}")
                else:
                    self._plugin_manager.enable_plugin(plugin_id)
                    self._log_plugin(f"● Enabled: {plugin.name}")
                self._save_plugin_state()
                # Tools / System / Apps tabs list only enabled plugins -> rebuild them,
                # otherwise a disabled tool stays visible until the next reload.
                self.call_later(self.refresh_dynamic_tabs)

    def on_input_submitted(self, event: Input.Submitted):
        val = event.value.strip()
        if not val:
            return
        
        if event.input.id == "pkg-input":
            self.run_home_cmd(["pkg", "install", val, "-y"], f"⬇ Installing {val}...")
            event.input.clear()
            event.input.display = False
        
        elif event.input.id == "cmd-input":
            self.run_home_shell(val)
            event.input.clear()
    
    # Tool installation
    def install_tool_by_id(self, tool_id: str):
        """Install a tool by ID (called on the UI thread; install_tool is the worker)."""
        tool = self._plugin_manager.get_tool(tool_id)
        if not tool:
            self._log_pkg(f"✗ Tool not found: {tool_id}")
            return

        self.install_tool(tool)

    @work(thread=True)
    def install_tool(self, tool: ToolPlugin):
        """Install a tool plugin."""
        rlog = self.query_one("#pkg-log", RichLog)
        
        def w(text, style=""):
            self.call_from_thread(rlog.write, Text(text, style) if style else Text(text))
        
        self.call_from_thread(rlog.clear)
        w(f"◈ Installing {tool.name}", "bold cyan")
        w("─" * 36, "dim #1a1a3e")
        
        steps = tool.get_install_steps()
        for i, step in enumerate(steps):
            w(f"\n[{i+1}/{len(steps)}] $ {step['command']}", "bold yellow")
            try:
                r = subprocess.run(
                    step['command'], 
                    shell=step.get('shell', True), 
                    capture_output=True, 
                    text=True, 
                    timeout=step.get('timeout', DEFAULT_STEP_TIMEOUT),
                    stdin=subprocess.DEVNULL,
                    cwd=step.get('cwd'),
                    env={**os.environ, **(step.get('env') or {})}
                )
            except (OSError, subprocess.SubprocessError) as exc:
                w(f"  ✗ {exc}", "bold red")
                return
            for line in (r.stdout + r.stderr).strip().splitlines():
                w(f"  {line}", "dim green")
            if r.returncode != 0:
                w(f"  ✗ Step failed with exit code {r.returncode}", "bold red")
                return
        
        # Verify installation
        if tool.verify_command:
            w("\n\uf002 Verifying installation...", "bold cyan")
            try:
                r = subprocess.run(tool.verify_command, shell=True, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
                if r.returncode == 0:
                    w(f"  ✓ Verified: {r.stdout.strip()}", "bold green")
                else:
                    w(f"  ⚠ Verification failed", "bold yellow")
            except:
                w(f"  ⚠ Could not verify", "bold yellow")
        
        w("\n" + "─" * 36, "dim #1a1a3e")
        w(f"✓  {tool.name} installed!", "bold green")
        
        if tool.metadata.post_install_message:
            w(f"\n{tool.metadata.post_install_message}", "bold cyan")
    
    def _log_pkg(self, message: str):
        try:
            log = self.query_one("#pkg-log", RichLog)
            log.write(message)
        except:
            pass
    
    # System commands
    def run_system_command_by_id(self, cmd_id: str):
        """Run a system command by ID (called on the UI thread; run_sys_cmd is the worker)."""
        cmd = self._plugin_manager.get_system_command(cmd_id)
        if not cmd:
            self._log_sys(f"✗ Command not found: {cmd_id}")
            return

        self.run_sys_cmd(cmd)

    @work(thread=True)
    def run_sys_cmd(self, cmd: SystemCommandPlugin):
        """Run a system command plugin."""
        rlog = self.query_one("#sys-log", RichLog)
        self.call_from_thread(rlog.clear)
        
        def w_header(text):
            t = Text(); t.append(f"\n◈ {text}\n", "bold cyan")
            self.call_from_thread(rlog.write, t)
        
        def w_kv(key, val):
            t = Text()
            t.append(f"  {key:<30}", "bold magenta")
            t.append("▸  ", "dim white")
            t.append(str(val), "bold green")
            self.call_from_thread(rlog.write, t)
        
        def w_raw(line):
            self.call_from_thread(rlog.write, Text(f"  {line}", "dim green"))
        
        w_header(cmd.name)
        self.call_from_thread(rlog.write, Text("─" * 40, "dim #1a1a3e"))
        
        # Special handler
        if cmd.special_handler:
            handler = self._plugin_manager.get_special_handler(cmd.special_handler)
            if handler:
                result = handler()
                for key, val in result.items():
                    w_kv(key, val)
                return
        
        try:
            r = subprocess.run(
                cmd.command, 
                shell=True, 
                capture_output=True, 
                text=True, 
                timeout=cmd.timeout,
                stdin=subprocess.DEVNULL
            )
            out = r.stdout.strip()
            err = r.stderr.strip()
            
            if not out and err:
                w_raw(f"⚠ {err[:200]}")
                return
            if not out:
                w_raw("(no output — check termux-api permissions)")
                return
            
            if cmd.json_output:
                parser = self._plugin_manager.get_parser(cmd.parser) if cmd.parser else None
                if parser:
                    parsed = parser(out)
                else:
                    import json
                    parsed = json.loads(out)
                
                for key, val in flatten_json(parsed):
                    if key == "__SEP__":
                        self.call_from_thread(
                            rlog.write, Text("  " + "─" * 38, "dim #1a1a3e")
                        )
                    else:
                        w_kv(key, val)
            else:
                for line in out.splitlines():
                    w_raw(line)
                    
        except subprocess.TimeoutExpired:
            w_raw(f"⏱ Timed out after {cmd.timeout}s")
        except Exception as e:
            w_raw(f"✗ {e}")
    
    def _log_sys(self, message: str):
        try:
            log = self.query_one("#sys-log", RichLog)
            log.write(message)
        except:
            pass
    
    # Special handlers
    def _handle_speedtest(self):
        """Handle speedtest special command."""
        return run_speedtest()
    
    def _parse_json(self, text: str):
        """Parse JSON output."""
        import json
        return json.loads(text)
    
    # App launching
    def launch_app_by_id(self, app_id: str):
        """Launch an app by ID."""
        app = self._plugin_manager.get_app(app_id)
        if not app:
            self._log_plugin(f"✗ App not found: {app_id}")
            return
        
        screen_class = app.get_screen_class()
        if screen_class:
            self.push_screen(screen_class())
        else:
            # Try to load the screen class dynamically
            class_name = app.screen_class_name
            if class_name:
                try:
                    module_path, class_name = class_name.rsplit('.', 1)
                    module = __import__(module_path, fromlist=[class_name])
                    screen_class = getattr(module, class_name)
                    app.set_screen_class(screen_class)
                    self.push_screen(screen_class())
                except Exception as e:
                    self._log_plugin(f"✗ Failed to load app: {e}")
            else:
                self._log_plugin(f"✗ No screen class for app: {app.name}")
    
    # Home tab commands
    @work(thread=True)
    def run_home_cmd(self, cmd, msg):
        log = self.query_one("#log-view", Log)
        self.call_from_thread(log.write_line, msg)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            self.call_from_thread(log.write_line, f"✗ {exc}")
            return
        for line in (r.stdout + r.stderr).splitlines():
            self.call_from_thread(log.write_line, line)
        if r.returncode == 0:
            self.call_from_thread(log.write_line, "✓ Done!")
        else:
            self.call_from_thread(log.write_line, f"✗ Exit code {r.returncode}")
    
    @work(thread=True)
    def run_home_shell(self, cmd):
        log = self.query_one("#log-view", Log)
        self.call_from_thread(log.write_line, f"$ {cmd}")
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            self.call_from_thread(log.write_line, f"✗ {exc}")
            return
        out = r.stdout + r.stderr
        for line in (out.splitlines() if out.strip() else ["(no output)"]):
            self.call_from_thread(log.write_line, line)
        if r.returncode != 0:
            self.call_from_thread(log.write_line, f"✗ Exit code {r.returncode}")
    
    async def reload_plugins(self):
        """Reload all plugins."""
        self._plugin_manager = PluginManager(self)
        self._plugin_manager.register_special_handler("speedtest", self._handle_speedtest)
        self._plugin_manager.register_parser("json", self._parse_json)
        self._plugin_manager.load_all_plugins()
        self._apply_saved_plugin_state()

        await self.refresh_dynamic_tabs()

        self._log_plugin("✓ Plugins reloaded")

    async def refresh_dynamic_tabs(self):
        """Rebuild the Tools / System / Apps / Plugins tabs from the plugin manager."""
        await self.populate_tools_tab()
        await self.populate_system_tab()
        await self.populate_apps_tab()
        self.populate_plugins_tab()

    def _apply_saved_plugin_state(self):
        """Switch off the plugins the user disabled in an earlier session."""
        for plugin_id in self._config.get("disabled_plugins", []):
            if self._plugin_manager.get_plugin(plugin_id):
                self._plugin_manager.disable_plugin(plugin_id)

    def _save_plugin_state(self):
        """Remember which plugins are switched off (the Plugins tab toggles used to reset on restart)."""
        disabled = sorted(p.id for p in self._plugin_manager._plugins.values() if not p.enabled)
        cfg = load_config()
        cfg["disabled_plugins"] = disabled
        save_config(cfg)
        self._config = cfg

    def show_plugin_config(self):
        """Show plugin configuration."""
        self._log_plugin("Plugin Configuration:")
        self._log_plugin("─" * 40)
        for plugin_id, plugin in self._plugin_manager._plugins.items():
            status = "●" if plugin.enabled else "○"
            self._log_plugin(f"{status} {plugin.name} ({plugin.metadata.plugin_type.value})")

    def action_theme_switcher(self):
        """Open theme customizer."""
        from plugins.apps.themecustomizer import ThemeCustomizerScreen
        self.push_screen(ThemeCustomizerScreen())

    async def action_refresh_all(self):
        """Refresh all data (Ctrl+R): weather, battery/memory, and every plugin-built tab."""
        self.fetch_weather()
        self.tick_sysinfo()
        await self.refresh_dynamic_tabs()
        self._log_plugin("\uf021 All data refreshed")

    def action_help(self):
        """Show help/shortcuts."""
        from plugins.apps.shortcuts import ShortcutsScreen
        self.push_screen(ShortcutsScreen())


def main():
    font_ready = setup_font()
    app = TermuxDashboard()
    try:
        app.run()
    finally:
        if font_ready:
            restore_font()


if __name__ == "__main__":
    main()
