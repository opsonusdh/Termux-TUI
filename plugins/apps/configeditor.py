"""
Config Editor App for Termux-TUI.
"""

from textual.app import ComposeResult
from utils.responsive import ResponsiveScreen
from textual.widgets import (
    Header, Footer, Button, Static, RichLog, Input, Select, Tree, TextArea
)
from textual.containers import Horizontal, Vertical
from textual import work
import os
import json
import yaml
import subprocess
from pathlib import Path


class ConfigEditorScreen(ResponsiveScreen):
    """Configuration file editor screen."""
    
    CSS = """
    ConfigEditorScreen {
        background: $background;
    }
    
    #config-tree {
        width: 22;
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #editor-pane {
        width: 1fr;
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
    }
    
    #editor-toolbar {
        height: 3;
        padding: 0 1;
        background: $panel;
    }
    
    #editor-toolbar-actions {
        layout: grid;
        grid-size: 3 2;
        grid-columns: 1fr 1fr 1fr;
        grid-rows: 3 3;
        height: 7;
        padding: 0 1;
        background: $panel;
        border-bottom: tall $primary-darken-3;
    }
    
    #config-editor {
        height: 1fr;
        background: $panel;
        color: #00ff41;
        border: none;
    }
    
    #editor-status {
        height: 3;
        padding: 0 1;
        color: $text-muted;
    }
    
    #editor-input {
        margin: 0 1;
    }
    
    .toolbar-btn {
        width: 100%;
        min-width: 0;
        height: 3;
        
        margin: 0;
    }

    #format-select {
        width: 100%;
        height: 3;
        column-span: 2;
    }

    ConfigEditorScreen.layout-compact #config-tree {
        width: 18;
    }
    ConfigEditorScreen.layout-compact #editor-toolbar-actions {
        padding: 0;
        grid-size: 2 3;
        grid-columns: 1fr 1fr;
        grid-rows: 3 3 3;
        height: 10;
    }
    """
    
    BINDINGS = [
        ("ctrl+s", "save", "Save"),
        ("ctrl+r", "reload", "Reload"),
        ("escape", "close", "Close"),
    ]
    
    # Common config file locations
    CONFIG_LOCATIONS = {
        "Shell": [
            ("~/.bashrc", "Bash RC"),
            ("~/.zshrc", "Zsh RC"),
            ("~/.config/fish/config.fish", "Fish Config"),
            ("~/.profile", "Profile"),
            ("~/.bash_aliases", "Bash Aliases"),
        ],
        "Termux": [
            ("~/.termux/termux.properties", "Termux Properties"),
            ("~/.termux/colors.properties", "Termux Colors"),
            ("~/.termux/font.ttf", "Termux Font (binary)"),
        ],
        "Git": [
            ("~/.gitconfig", "Git Config"),
            ("~/.gitignore_global", "Global Gitignore"),
        ],
        "SSH": [
            ("~/.ssh/config", "SSH Config"),
            ("~/.ssh/authorized_keys", "Authorized Keys"),
        ],
        "Editors": [
            ("~/.vimrc", "Vim RC"),
            ("~/.config/nvim/init.vim", "Neovim Init"),
            ("~/.config/nvim/init.lua", "Neovim Lua"),
            ("~/.nanorc", "Nano RC"),
        ],
        "Tools": [
            ("~/.config/htop/htoprc", "Htop Config"),
            ("~/.tmux.conf", "Tmux Config"),
            ("~/.screenrc", "Screen RC"),
            ("~/.curlrc", "Curl RC"),
            ("~/.wgetrc", "Wget RC"),
        ],
        "Package Managers": [
            ("~/.pip/pip.conf", "Pip Config"),
            ("~/.npmrc", "NPM Config"),
            ("~/.cargo/config.toml", "Cargo Config"),
        ],
        "Custom": [],
    }
    
    def __init__(self):
        super().__init__()
        self._current_file = None
        self._original_content = ""
        self._modified = False
        self._input_mode = "path"       # what the shared #editor-input is currently asking for: "path" | "search"
        self._discard_armed = False     # first Back/Reload/switch with unsaved edits only warns

    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="configeditor-back-btn", classes="app-back-btn")
            yield Static("◈ CONFIG EDITOR ◈", classes="app-topbar-title")
        with Horizontal():
            yield Tree("⚙ Config Files", id="config-tree")
            with Vertical(id="editor-pane"):
                with Horizontal(id="editor-toolbar"):
                    yield Static("\uf044 Config Editor", id="editor-title")
                with Horizontal(id="editor-toolbar-actions"):
                    yield Button("\uf0c7 Save", id="save-btn", classes="toolbar-btn", variant="success")
                    yield Button("\uf021 Reload", id="reload-btn", classes="toolbar-btn")
                    yield Button("\uf07c New", id="new-btn", classes="toolbar-btn")
                    yield Button("\uf002 Search", id="search-btn", classes="toolbar-btn")
                    yield Select([
                        ("Auto-detect", "auto"),
                        ("JSON", "json"),
                        ("YAML", "yaml"),
                        ("TOML", "toml"),
                        ("INI", "ini"),
                        ("Shell", "sh"),
                        ("Plain Text", "text"),
                    ], id="format-select", value="auto")
                yield Input(placeholder="", id="editor-input")
                yield TextArea.code_editor("", language=None, id="config-editor", theme="monokai")
                yield Static("", id="editor-status")
    
    def on_mount(self) -> None:
        tree = self.query_one("#config-tree", Tree)
        tree.show_root = False
        tree.guide_depth = 3
        
        for category, configs in self.CONFIG_LOCATIONS.items():
            cat_node = tree.root.add(category, expand=category in ["Shell", "Termux"])
            for path, label in configs:
                exists = os.path.exists(os.path.expanduser(path))
                icon = "✅" if exists else "⭕"
                cat_node.add_leaf(f"{icon} {label}", data={"path": path, "label": label, "exists": exists})
        
        custom_node = tree.root.add("➕ Custom Files", expand=True)
        custom_node.add_leaf("➕ Open any file...", data={"path": "custom", "label": "Open Custom"})
        
        # Disable editor until file loaded
        editor = self.query_one("#config-editor", TextArea)
        editor.read_only = True
        editor.placeholder = "Select a config file from the tree to edit..."
        self.query_one("#editor-input", Input).display = False
    
    def _log(self, message: str) -> None:
        # Messages go to the status bar
        status = self.query_one("#editor-status", Static)
        status.update(message)
    
    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        node_data = event.node.data
        if not node_data:
            return
        if node_data.get("path") == "custom":
            self._prompt("path", "Full path of the file to open (it is created if missing), then Enter")
        elif self._confirm_discard():
            self.load_config_file(node_data["path"], node_data["label"])

    # ---- shared input row (open custom file / new file / search) -------------------
    def _prompt(self, mode: str, placeholder: str) -> None:
        self._input_mode = mode
        box = self.query_one("#editor-input", Input)
        box.placeholder = placeholder
        box.value = ""
        box.display = True
        box.focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "editor-input":
            return
        value = event.value.strip()
        if self._input_mode == "search":
            if value:
                self._search_next(value)
            else:
                event.input.display = False      # empty Enter closes the search box
            return
        event.input.display = False
        event.input.value = ""
        if value and self._confirm_discard():
            self.load_config_file(value, os.path.basename(value) or value)

    def _search_next(self, term: str) -> None:
        """Select the next occurrence of `term` after the cursor (wraps to the top)."""
        editor = self.query_one("#config-editor", TextArea)
        text = editor.text
        row, col = editor.cursor_location
        lines = text.split("\n")
        offset = sum(len(line) + 1 for line in lines[:row]) + col
        idx = text.find(term, offset)
        wrapped = False
        if idx == -1:
            idx = text.find(term, 0)
            wrapped = True
        if idx == -1:
            self._log(f"✗ Not found: {term}")
            return
        r = text.count("\n", 0, idx)
        c = idx - (text.rfind("\n", 0, idx) + 1)
        editor.cursor_location = (r, c + len(term))
        try:
            from textual.widgets.text_area import Selection
            editor.selection = Selection((r, c), (r, c + len(term)))
        except Exception:
            pass
        self._log(f"Found at line {r + 1}" + (" (wrapped to top)" if wrapped else ""))

    def _confirm_discard(self) -> bool:
        """True when the editor contents may be thrown away: no unsaved edits, or asked twice."""
        if not self._modified:
            return True
        if self._discard_armed:
            self._discard_armed = False
            return True
        self._discard_armed = True
        self._log("⚠ Unsaved changes! Repeat the action to discard them, or press Save first.")
        return False

    # ---- highlighting language ----------------------------------------------------
    # TextArea only knows a handful of named languages and raises LanguageDoesNotExist for
    # anything else ("sh", "ini", "text", "lua" ...). Map our format names onto what it
    # supports and fall back to plain text (None) instead of failing.
    _TEXTAREA_LANGUAGES = {
        "json": "json", "yaml": "yaml", "toml": "toml", "py": "python", "js": "javascript",
        "sh": "bash", "css": "css", "html": "html", "xml": "xml", "sql": "sql",
    }

    def _set_editor_language(self, editor: TextArea, fmt: str) -> None:
        target = self._TEXTAREA_LANGUAGES.get(fmt)
        available = getattr(editor, "available_languages", None)
        if target is not None and available is not None and target not in available:
            target = None
        try:
            editor.language = target
        except Exception:
            editor.language = None

    def _effective_format(self) -> str:
        """The format selected in the dropdown; 'auto' means: detect from the file name."""
        fmt = self.query_one("#format-select", Select).value
        if fmt == "auto" and self._current_file:
            return self._detect_language(self._current_file)
        return "text" if fmt == "auto" else fmt

    def load_config_file(self, path: str, label: str) -> None:
        """Load a configuration file."""
        expanded_path = os.path.expanduser(path)
        
        if not os.path.exists(expanded_path):
            # Offer to create
            self._log(f"File doesn't exist: {expanded_path}")
            self.app.bell()  # audible hint that a new, empty file is being created
            try:
                os.makedirs(os.path.dirname(expanded_path), exist_ok=True)
                with open(expanded_path, 'w') as f:
                    f.write("")
            except Exception as e:
                self._log(f"✗ Cannot create file: {e}")
                return
        
        try:
            # Detect binary content before treating it as editable text --
            # errors='ignore' text-mode reads silently mangle binary files
            # (e.g. a .ttf font) into unreadable garbage instead of failing.
            with open(expanded_path, 'rb') as f:
                chunk = f.read(8192)
            is_binary = b'\x00' in chunk or (
                chunk and sum(1 for b in chunk if b < 9 or (13 < b < 32)) / len(chunk) > 0.3
            )
            
            editor = self.query_one("#config-editor", TextArea)
            
            if is_binary:
                size = os.path.getsize(expanded_path)
                editor.text = (
                    f"# {label} is a binary file ({size:,} bytes) and can't be shown as text.\n"
                    f"# Path: {expanded_path}\n"
                )
                editor.language = None
                editor.read_only = True
                self._current_file = None
                self._original_content = None
                self._modified = False
                self.query_one("#editor-title", Static).update(f"\uf044 {label} (binary — read-only)")
                self._update_status()
                return
            
            with open(expanded_path, 'r', errors='ignore') as f:
                content = f.read()
            
            self._current_file = expanded_path
            self._original_content = content
            self._modified = False
            
            editor.read_only = False
            editor.text = content
            
            # Auto-detect language. The dropdown stays on "auto" (it used to be overwritten with the
            # first file's language, so every later file kept that language and, for e.g. "lua" or
            # "vim", Select.value= raised InvalidSelectValueError).
            self._set_editor_language(editor, self._effective_format())
            
            self.query_one("#editor-title", Static).update(f"\uf044 {label}")
            self._update_status()
            
        except Exception as e:
            self._log(f"✗ Error loading file: {e}")
    
    def _detect_language(self, path: str) -> str:
        """Detect language from file extension."""
        ext = Path(path).suffix.lower()
        name = Path(path).name.lower()
        
        if ext in ['.json']:
            return 'json'
        elif ext in ['.yaml', '.yml']:
            return 'yaml'
        elif ext in ['.toml']:
            return 'toml'
        elif ext in ['.ini', '.cfg', '.conf', '.config', '.properties']:
            return 'ini'
        elif ext in ['.sh', '.bash', '.zsh', '.fish'] or name in ['bashrc', 'zshrc', 'profile', 'bash_aliases']:
            return 'sh'
        elif ext in ['.py', '.js', '.ts', '.lua', '.vim', '.rc']:
            return ext[1:]
        else:
            return 'text'
    
    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        if event.text_area.id == "config-editor":
            self._modified = event.text_area.text != self._original_content
            self._discard_armed = False
            self._update_status()
    
    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "format-select":
            editor = self.query_one("#config-editor", TextArea)
            self._set_editor_language(editor, self._effective_format())

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "configeditor-back-btn":
            self.action_close()
        elif bid == "save-btn":
            self.save_config()
        elif bid == "reload-btn":
            self.reload_config()
        elif bid == "new-btn":
            self.new_config()
        elif bid == "search-btn":
            self.action_search()
    
    def save_config(self) -> None:
        """Save the current configuration."""
        if not self._current_file:
            self._log("✗ No file loaded")
            return
        
        editor = self.query_one("#config-editor", TextArea)
        content = editor.text
        
        # Validate based on format
        fmt = self._effective_format()
        
        if fmt == "json":
            try:
                json.loads(content)
            except json.JSONDecodeError as e:
                self._log(f"✗ Invalid JSON: {e}")
                return
        elif fmt == "yaml":
            try:
                yaml.safe_load(content)
            except yaml.YAMLError as e:
                self._log(f"✗ Invalid YAML: {e}")
                return
        elif fmt == "toml":
            try:
                import tomli
                tomli.loads(content)
            except Exception as e:
                self._log(f"✗ Invalid TOML: {e}")
                return
        
        try:
            # Backup original
            backup_path = self._current_file + ".bak"
            with open(backup_path, 'w') as f:
                f.write(self._original_content)
            
            # Write new content
            with open(self._current_file, 'w') as f:
                f.write(content)
            
            self._original_content = content
            self._modified = False
            self._discard_armed = False
            self._log(f"✓ Saved to {self._current_file} (backup: .bak)")
            self._update_status()
            
        except Exception as e:
            self._log(f"✗ Save failed: {e}")
    
    def reload_config(self) -> None:
        """Reload the current configuration file."""
        if self._current_file and self._confirm_discard():
            self.load_config_file(self._current_file, os.path.basename(self._current_file))
    
    def new_config(self) -> None:
        """Create a new config file: ask for its path (missing files are created on open)."""
        self._prompt("path", "Path of the new file (e.g. ~/.config/myapp.conf), then Enter")

    def _update_status(self) -> None:
        status = self.query_one("#editor-status", Static)
        if self._current_file:
            mod = " ●" if self._modified else ""
            lines = len(self.query_one("#config-editor", TextArea).text.splitlines())
            status.update(f"\uf15b {os.path.basename(self._current_file)}{mod} | {lines} lines | {self._current_file}")
        else:
            status.update("No file loaded")
    
    def action_save(self) -> None:
        self.save_config()
    
    def action_reload(self) -> None:
        self.reload_config()
    
    def action_search(self) -> None:
        if not self._current_file:
            self._log("✗ Open a file first")
            return
        self._prompt("search", "Search text - Enter = next match, empty Enter = close")

    def action_close(self) -> None:
        # Leaving used to discard unsaved edits silently.
        if self._confirm_discard():
            self.app.pop_screen()


def register_plugin():
    """Register the Config Editor app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="configeditor",
        name="Config Editor",
        description="Edit configuration files with syntax highlighting",
        category="System",
        icon="⚙",
        screen_class="plugins.apps.configeditor.ConfigEditorScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()