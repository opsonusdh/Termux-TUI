"""
Keyboard Shortcuts App for Termux-TUI.
"""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Header, Footer, Button, Static, RichLog, DataTable, Input
)
from textual.containers import Horizontal, HorizontalScroll, Vertical, VerticalScroll
from textual import work
from rich.text import Text


class ShortcutsScreen(Screen):
    """Keyboard shortcuts reference screen."""
    
    CSS = """
    ShortcutsScreen {
        background: $background;
    }
    
    #shortcuts-table {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #category-filter {
        height: 5;
        padding: 0 1;
        background: $panel;
        border-bottom: tall $primary-darken-3;
    }
    
    .filter-btn {
        min-width: 0;
        margin: 0 1 0 0;
    }
    """
    
    BINDINGS = [
        ("escape", "close", "Close"),
    ]
    
    # Keyboard shortcuts organized by category
    SHORTCUTS = {
        "Global": [
            ("Ctrl+Q", "Quit application"),
            ("Ctrl+T", "Theme customizer"),
            ("Ctrl+R", "Refresh all data (weather, battery, tabs)"),
            ("F1", "Show this shortcuts screen"),
            ("Esc", "Close the current plugin screen"),
        ],
        "Navigation": [
            ("Tab", "Next focusable element"),
            ("Shift+Tab", "Previous focusable element"),
            ("↑/↓", "Navigate lists/tables"),
            ("←/→", "Navigate tabs/horizontal"),
            ("Home", "First item"),
            ("End", "Last item"),
            ("PgUp/PgDn", "Page up/down"),
        ],
        "Tabs": [
            ("Click a tab title", "Switch tab"),
            ("←/→", "Switch tab while the tab bar is focused"),
        ],
        "Home Tab": [
            ("Enter (on pkg-input)", "Install package"),
            ("Enter (on cmd-input)", "Run shell command"),
            ("Click recent-btn", "Run recent command"),
        ],
        "Tools Tab": [
            ("Click tool card", "Select tool"),
            ("Click INSTALL", "Install selected tool"),
        ],
        "System Tab": [
            ("Click sys-btn", "Run system command"),
        ],
        "Apps Tab": [
            ("Click app button", "Launch app"),
        ],
        "Process Manager": [
            ("R", "Refresh process list"),
            ("K", "Kill selected process (press twice to confirm)"),
            ("S", "Search/filter"),
            ("Enter", "Show process details"),
        ],
        "Network Scanner": [
            ("Click Start Scan", "Begin network scan"),
            ("Click Stop", "Stop current scan"),
            ("Click Export", "Export results to JSON"),
        ],
        "Log Viewer": [
            ("R", "Reload current log"),
            ("F", "Focus filter input"),
            ("C", "Clear filter"),
            ("G", "Go to line"),
        ],
        "Config Editor": [
            ("Ctrl+S", "Save config"),
            ("Ctrl+R", "Reload config"),
            ("Esc / Back", "Close (asks twice if there are unsaved changes)"),
        ],
        "System Dashboard": [
            ("R", "Refresh all metrics"),
        ],
        "Package Manager": [
            ("I", "Install selected package"),
            ("R", "Remove selected package (press twice to confirm)"),
            ("U", "Update package lists"),
            ("S", "Focus search"),
        ],
        "Music Player": [
            ("Click play / prev / next", "Play-pause, previous, next track"),
            ("Search box", "Type to filter songs"),
            ("≡ button", "Music settings (folders, play mode)"),
        ],
        "File Browser": [
            ("Enter / click on a folder", "Open the folder"),
            ("Enter / click on a file", "View the file"),
            ("Up button", "Go to the parent folder"),
            ("Path box + Enter", "Jump to a path"),
        ],
    }
    
    def __init__(self):
        super().__init__()
        self._current_category = "All"
        self._all_shortcuts = []
        self._build_shortcut_list()
    
    def _build_shortcut_list(self):
        """Build flat list of all shortcuts."""
        for category, shortcuts in self.SHORTCUTS.items():
            for key, desc in shortcuts:
                self._all_shortcuts.append({
                    "category": category,
                    "key": key,
                    "description": desc,
                })
    
    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="shortcuts-back-btn", classes="app-back-btn")
            yield Static("◈ SHORTCUTS ◈", classes="app-topbar-title")
        with Vertical():
            yield Static("Filter by category:", classes="filter-label")
            with HorizontalScroll(id="category-filter"):
                yield Button("All", id="filter-all", classes="filter-btn", variant="primary")
                for cat in self.SHORTCUTS.keys():
                    yield Button(cat, id=f"filter-{cat.lower().replace(' ', '-')}", classes="filter-btn")
            
            yield DataTable(id="shortcuts-table", cursor_type="row")
            
            with Horizontal():
                yield Static("Press keys shown to trigger actions. Some are context-sensitive.")
    
    def on_mount(self) -> None:
        table = self.query_one("#shortcuts-table", DataTable)
        table.add_columns("Category", "Key", "Description")
        table.zebra_stripes = True
        self._update_table()
    
    def _update_table(self) -> None:
        table = self.query_one("#shortcuts-table", DataTable)
        table.clear()
        
        for sc in self._all_shortcuts:
            if self._current_category == "All" or sc["category"] == self._current_category:
                table.add_row(Text(sc["category"]), Text(sc["key"]), Text(sc["description"]))
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "shortcuts-back-btn":
            self.action_close()
        elif bid.startswith("filter-"):
            cat = bid[7:].replace("-", " ").title()
            if cat == "All":
                self._current_category = "All"
            else:
                # Find matching category
                for c in self.SHORTCUTS.keys():
                    if c.lower().replace(" ", "-") == bid[7:]:
                        self._current_category = c
                        break
            
            # Update button styles
            for btn in self.query(".filter-btn"):
                btn.variant = "default"
            event.button.variant = "primary"
            
            self._update_table()
    
    def action_close(self) -> None:
        self.app.pop_screen()


def register_plugin():
    """Register the Shortcuts app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="shortcuts",
        name="Shortcuts",
        description="Keyboard shortcuts reference",
        category="System",
        icon="⌨",
        screen_class="plugins.apps.shortcuts.ShortcutsScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()