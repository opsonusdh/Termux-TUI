"""
Log Viewer App for Termux-TUI.
"""

from textual.app import ComposeResult
from utils.responsive import ResponsiveScreen
from textual.widgets import (
    Header, Footer, Button, Static, RichLog, Input, Select, Tree
)
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual import work
import os
import subprocess
import json
from datetime import datetime
from rich.text import Text
from utils.helpers import plain

# Termux's real prefix (e.g. /data/data/com.termux/files/usr) -- desktop-Linux
# paths like /var/log/syslog don't exist in this sandbox at all.
_PREFIX = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")


class LogViewerScreen(ResponsiveScreen):
    """Log viewer screen."""
    
    CSS = """
    LogViewerScreen {
        background: $background;
    }
    
    #log-tree {
        width: 22;
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #log-content {
        width: 1fr;
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
        color: #00ff41;
    }
    
    #filter-row {
        height: 4;
        padding: 0 1;
        background: $panel;
        border-bottom: tall $primary-darken-3;
    }
    
    #logview-action-row {
        height: 3;
        padding: 0 1;
        background: $panel;
    }
    
    .filter-input {
        width: 1fr;
        min-width: 8;
        margin: 0 1 0 0;
    }

    #filter-preset {
        width: 14;
    }

    #logview-action-row Button {
        min-width: 0;
        
    }

    LogViewerScreen.layout-compact #log-tree {
        width: 18;
    }
    LogViewerScreen.layout-compact #filter-row {
        padding: 0;
    }
    LogViewerScreen.layout-compact #filter-preset {
        width: 12;
    }
    LogViewerScreen.layout-compact #logview-action-row {
        padding: 0;
        layout: grid;
        grid-size: 2 2;
        grid-columns: 1fr 1fr;
        grid-rows: 3 3;
        height: 6;
    }
    LogViewerScreen.layout-compact #logview-action-row Button {
        width: 100%;
        height: 3;
    }
    
    #log-stats {
        height: 3;
        padding: 0 1;
        color: $text-muted;
    }
    """
    
    BINDINGS = [
        ("r", "refresh", "Refresh"),
        ("f", "filter", "Filter"),
        ("c", "clear_filter", "Clear Filter"),
        ("g", "goto_line", "Go to Line"),
        ("escape", "close", "Close"),
    ]
    
    # Common log locations
    LOG_SOURCES = {
        "System": [
            (f"{_PREFIX}/var/log/apt/history.log", "APT History"),
            (f"{_PREFIX}/var/log/apt/term.log", "APT Terminal Log"),
            ("/proc/version", "Kernel Version"),
        ],
        "Termux": [
            ("~/.termux/termux.log", "Termux Log"),
            ("~/.termux/bootstrap.log", "Bootstrap Log"),
        ],
        "Applications": [
            ("~/.cache/termux-tui/logs", "TUI Logs"),
            ("~/.local/share/termux-api", "Termux-API"),
        ],
        "Custom": [],
    }
    
    def __init__(self):
        super().__init__()
        self._current_file = None
        self._filter_text = ""
        self._lines = []
        self._filtered_lines = []
        self._input_mode = "filter"   # what #filter-input is asking for: "filter" | "path" | "goto"
        self._custom_paths = []
    
    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="logview-back-btn", classes="app-back-btn")
            yield Static("◈ LOG VIEWER ◈", classes="app-topbar-title")
        with Horizontal():
            yield Tree("\uf07b Log Sources", id="log-tree")
            with Vertical():
                with Horizontal(id="filter-row"):
                    yield Input(placeholder="Filter (regex)...", id="filter-input", classes="filter-input")
                    yield Select([
                        ("All", "all"),
                        ("Errors only", "error"),
                        ("Warnings only", "warning"),
                        ("Last 100 lines", "tail100"),
                        ("Last 500 lines", "tail500"),
                    ], id="filter-preset", value="all")
                with Horizontal(id="logview-action-row"):
                    yield Button("\uf021 Refresh", id="refresh-btn", variant="primary")
                    yield Button("\uf07c Open", id="open-btn")
                    yield Button("\uf0c7 Save As", id="save-btn")
                yield Static("", id="log-stats")
                yield RichLog(id="log-content", markup=True, wrap=True)
    
    def on_mount(self) -> None:
        tree = self.query_one("#log-tree", Tree)
        tree.show_root = False
        tree.guide_depth = 3
        
        # Populate tree with log sources
        for category, logs in self.LOG_SOURCES.items():
            cat_node = tree.root.add(category, expand=True)
            for path, label in logs:
                cat_node.add_leaf(f"\uf15b {label}", data={"path": path, "label": label})
        
        # Add custom paths node
        custom_node = tree.root.add("➕ Custom Paths", expand=True)
        custom_node.add_leaf("➕ Add custom log file...", data={"path": "custom", "label": "Add Custom"})
        
        self._load_recent_logs()
    
    def _load_recent_logs(self) -> None:
        """Load recent log files from known locations."""
        pass
    
    def _log(self, message: str) -> None:
        log = self.query_one("#log-content", RichLog)
        log.write(Text(message))
    
    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        node_data = event.node.data
        if node_data and node_data.get("path") != "custom":
            self.load_log_file(node_data["path"], node_data["label"])
        elif node_data and node_data.get("path") == "custom":
            self._prompt("path", "Enter full path to log file...")

    # ---- the single input box has three jobs, tracked by an explicit mode ----------
    # It used to guess from the typed text: anything starting with "/", "~" or "." was
    # treated as a file path, so a regex filter such as ".*error" or "." failed with
    # "File not found" instead of filtering.
    def _prompt(self, mode: str, placeholder: str) -> None:
        self._input_mode = mode
        box = self.query_one("#filter-input", Input)
        box.placeholder = placeholder
        box.value = ""
        box.focus()

    def _end_prompt(self) -> None:
        self._input_mode = "filter"
        box = self.query_one("#filter-input", Input)
        box.placeholder = "Filter (regex)..."

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "filter-input":
            return
        value = event.value.strip()
        mode = self._input_mode
        if mode != "filter":
            self._end_prompt()
            event.input.value = ""
            if not value:
                return
            if mode == "path":
                self.load_log_file(value, os.path.basename(value) or value)
            elif mode == "goto":
                self._goto_line(value)
            return
        self._filter_text = value
        self._apply_filter()

    def _goto_line(self, text: str) -> None:
        try:
            n = int(text)
        except ValueError:
            self._log(f"✗ Not a line number: {text}")
            return
        shown = min(len(self._filtered_lines), 5000)
        n = max(1, min(n, max(shown, 1)))
        self.query_one("#log-content", RichLog).scroll_to(y=n - 1, animate=False)
        self._log(f"→ line {n} of {shown} shown")

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "filter-preset":
            self._apply_preset(event.value)
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "logview-back-btn":
            self.action_close()
        elif bid == "refresh-btn":
            if self._current_file:
                self.load_log_file(self._current_file, os.path.basename(self._current_file))
        elif bid == "open-btn":
            self._prompt("path", "Enter full path to log file...")
        elif bid == "save-btn":
            self.save_log()
    
    def load_log_file(self, path: str, label: str) -> None:
        """Load a log file."""
        expanded_path = os.path.expanduser(path)
        if not os.path.exists(expanded_path):
            self._log(f"✗ File not found: {expanded_path}")
            return
        if os.path.isdir(expanded_path):
            names = sorted(os.listdir(expanded_path))
            self._log(f"✗ {expanded_path} is a directory - open one of its {len(names)} entries:")
            for name in names[:30]:
                self._log(f"    {name}")
            return
        
        try:
            # Get file size
            size = os.path.getsize(expanded_path)
            if size > 10 * 1024 * 1024:  # 10MB limit
                self._log(f"⚠ Large file ({size/1024/1024:.1f}MB). Loading last 5000 lines...")
                r = subprocess.run(["tail", "-5000", expanded_path], capture_output=True, text=True)
                content = r.stdout
            else:
                with open(expanded_path, 'r', errors='ignore') as f:
                    content = f.read()
            
            self._current_file = expanded_path
            self._lines = content.splitlines()
            self._filter_text = ""
            self.query_one("#filter-input", Input).value = ""
            self.query_one("#filter-preset", Select).value = "all"
            self._apply_filter()
            self._update_stats(label)
            self._log(f"✓ Loaded: {label} ({len(self._lines)} lines)")
            
        except Exception as e:
            self._log(f"✗ Error loading file: {e}")
    
    def _apply_filter(self) -> None:
        """Apply current filter."""
        log = self.query_one("#log-content", RichLog)
        log.clear()
        
        if not self._filter_text:
            self._filtered_lines = self._lines
        else:
            import re
            try:
                pattern = re.compile(self._filter_text, re.IGNORECASE)
                self._filtered_lines = [line for line in self._lines if pattern.search(line)]
            except re.error:
                self._filtered_lines = [line for line in self._lines if self._filter_text.lower() in line.lower()]
        
        # Limit display to 5000 lines
        display_lines = self._filtered_lines[-5000:]
        for line in display_lines:
            log.write(self._styled(line))
        
        self._update_stats()
    
    def _apply_preset(self, preset: str) -> None:
        """Apply a preset filter."""
        if preset == "error":
            self._filter_text = "error|fail|fatal|exception"
        elif preset == "warning":
            self._filter_text = "warn|warning"
        elif preset == "tail100":
            self._filtered_lines = self._lines[-100:]
            self._render_filtered()
            return
        elif preset == "tail500":
            self._filtered_lines = self._lines[-500:]
            self._render_filtered()
            return
        else:
            self._filter_text = ""
        
        self.query_one("#filter-input", Input).value = self._filter_text
        self._apply_filter()
    
    def _render_filtered(self) -> None:
        log = self.query_one("#log-content", RichLog)
        log.clear()
        for line in self._filtered_lines:
            log.write(self._styled(line))
        self._update_stats()

    @staticmethod
    def _styled(line: str) -> Text:
        """Colour errors/warnings. Built as Text so brackets in a log line (e.g. "[/data/x]",
        "[error]") are literal; as markup they raised MarkupError or silently vanished."""
        low = line.lower()
        if "error" in low or "fail" in low:
            return Text(line, style="bold red")
        if "warn" in low:
            return Text(line, style="bold yellow")
        return Text(line)
    
    def _update_stats(self, label: str = "") -> None:
        stats = self.query_one("#log-stats", Static)
        total = len(self._lines)
        filtered = len(self._filtered_lines)
        if label:
            stats.update(plain(f"\uf15b {label} | Total: {total} lines | Showing: {filtered} lines"))
        else:
            stats.update(f"Total: {total} lines | Showing: {filtered} lines")
    
    def save_log(self) -> None:
        """Save filtered log to file."""
        if not self._filtered_lines:
            self._log("✗ No log content to save")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"log_export_{timestamp}.txt"
        try:
            with open(filename, 'w') as f:
                f.write('\n'.join(self._filtered_lines))
            self._log(f"✓ Saved {len(self._filtered_lines)} lines to {os.path.abspath(filename)}")
        except Exception as e:
            self._log(f"✗ Save failed: {e}")
    
    def action_refresh(self) -> None:
        if self._current_file:
            self.load_log_file(self._current_file, os.path.basename(self._current_file))
    
    def action_filter(self) -> None:
        self._end_prompt()
        self.query_one("#filter-input", Input).focus()
    
    def action_clear_filter(self) -> None:
        self._end_prompt()
        self._filter_text = ""
        self.query_one("#filter-input", Input).value = ""
        self.query_one("#filter-preset", Select).value = "all"
        self._apply_filter()
    
    def action_goto_line(self) -> None:
        if not self._filtered_lines:
            self._log("✗ Open a log first")
            return
        self._prompt("goto", "Line number, then Enter...")
    
    def action_close(self) -> None:
        self.app.pop_screen()


def register_plugin():
    """Register the Log Viewer app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="logviewer",
        name="Log Viewer",
        description="View and filter system and application logs",
        category="System",
        icon="\uf0ea",
        screen_class="plugins.apps.logviewer.LogViewerScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()