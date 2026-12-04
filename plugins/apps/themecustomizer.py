"""
Theme Customizer App for Termux-TUI.
"""

from textual.app import ComposeResult
from utils.responsive import ResponsiveScreen
from textual.widgets import (
    Header, Footer, Button, Static, Input, Select, RichLog
)
from textual.containers import Horizontal, Vertical, VerticalScroll, Grid
from textual import work
import json
import os
import re
from rich.text import Text
from utils.helpers import load_config, save_config
from utils.themes import THEMES, THEME_COLOR_KEYS, CUSTOM_THEME_NAME, build_custom_theme, theme_colors

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def normalize_color(value) -> "str | None":
    """'#rrggbb' for a colour Textual understands (hex or a CSS name), else None.

    Typed text used to be pasted straight into Rich markup tags, so a stray "[" or "/" in a
    colour field could break the preview; only validated hex strings are ever used now.
    """
    value = (value or "").strip()
    if _HEX.match(value):
        if len(value) == 4:                      # "#abc" -> "#aabbcc"
            value = "#" + "".join(ch * 2 for ch in value[1:])
        return value.lower()
    if not value or value.startswith("$"):       # "$panel"-style variables are not colours
        return None
    try:
        from textual.color import Color
        return Color.parse(value).hex
    except Exception:
        return None


class ThemeCustomizerScreen(ResponsiveScreen):
    """Theme customizer screen."""
    
    CSS = """
    ThemeCustomizerScreen {
        background: $background;
    }
    
    #theme-editor {
        height: 1fr;
        border: double $primary-darken-3;
        background: $panel;
        color: #00ff41;
    }
    
    #theme-toolbar {
        height: 4;
        padding: 0 1;
        background: $panel;
        border-bottom: tall $primary-darken-3;
    }
    
    ThemeCustomizerScreen.layout-compact #theme-toolbar {
        layout: grid;
        grid-size: 2 2;
        grid-columns: 1fr 1fr;
        grid-rows: 3 3;
        height: 7;
    }
    ThemeCustomizerScreen.layout-compact #theme-toolbar Button {
        width: 100%;
        height: 3;
    }

    #preset-grid {
        grid-size: 4;
        grid-columns: 1fr 1fr 1fr 1fr;
        grid-gutter: 1;
        height: 20;
    }
    
    ThemeCustomizerScreen.layout-compact #preset-grid {
        grid-size: 2;
        grid-columns: 1fr 1fr;
    }

    .preset-btn {
        width: 100%;
        min-width: 0;
        height: 100%;
        border: tall $primary-darken-3;
    }
    
    .preset-btn.active {
        border: tall #00ffff;
    }
    
    #color-pickers {
        height: 20;
        padding: 1;
        background: $panel;
        border: tall $primary-darken-3;
    }
    
    .color-row {
        height: 3;
        margin: 1 0;
    }
    
    .color-label {
        width: 20;
        color: #00ffff;
    }
    
    #import-path {
        margin: 0 1;
    }
    """
    
    BINDINGS = [
        ("escape", "close", "Close"),
    ]
    
    # Presets are DERIVED from the real Theme objects (utils/themes.py). This used to be a second
    # hand-written copy with different colours (e.g. "dark": primary #c9b8f0 here, but #5b8dd9 in
    # the theme the app really applies), so the preview never matched the result.
    PRESETS = {
        t.name: {
            "name": t.name.replace("-", " ").title() + (" (Default)" if t.name == "jarvis" else ""),
            "colors": theme_colors(t),
        }
        for t in THEMES
    }

    def __init__(self):
        super().__init__()
        self._current_preset = "jarvis"
        self._custom_colors = {}      # only colours that DIFFER from the current preset

    def compose(self) -> ComposeResult:
        with Horizontal(classes="app-topbar"):
            yield Button("← Back", id="theme-back-btn", classes="app-back-btn")
            yield Static("◈ THEME CUSTOMIZER ◈", classes="app-topbar-title")
        with Vertical():
            with Horizontal(id="theme-toolbar"):
                yield Button("\uf0c7 Save Theme", id="save-btn", variant="success")
                yield Button("\uf021 Reset", id="reset-btn")
                yield Button("\uf019 Export", id="export-btn")
                yield Button("\uf093 Import", id="import-btn")
            yield Input(placeholder="Path of an exported theme .json, then Enter", id="import-path")

            with VerticalScroll():
                yield Static("\uf1fc Theme Presets", classes="tool-category")
                with Grid(id="preset-grid"):
                    for preset_id, preset in self.PRESETS.items():
                        active = " active" if preset_id == self._current_preset else ""
                        yield Button(preset["name"], id=f"preset-{preset_id}",
                                     classes=f"preset-btn{active}")

                yield Static("\uf1fc Custom Colors", classes="tool-category")
                with Vertical(id="color-pickers"):
                    base = self.PRESETS[self._current_preset]["colors"]
                    for color_key in THEME_COLOR_KEYS:
                        with Horizontal(classes="color-row"):
                            yield Static(f"{color_key}:", classes="color-label")
                            yield Input(placeholder=base[color_key], id=f"color-{color_key}",
                                        value=base[color_key])

                yield Static("\uf044 Live Preview", classes="tool-category")
                yield RichLog(id="theme-preview", markup=True, wrap=True)

    def on_mount(self) -> None:
        self.query_one("#import-path", Input).display = False
        self._load_current_theme()
        self._update_preview()

    def _load_current_theme(self) -> None:
        """Show the theme that is active right now (the colour boxes used to keep the Jarvis values)."""
        config = load_config()
        theme = config.get("theme", "jarvis")
        custom = config.get("custom_colors")
        if theme == CUSTOM_THEME_NAME and isinstance(custom, dict) and custom:
            base = config.get("custom_base", "jarvis")
            self._current_preset = base if base in self.PRESETS else "jarvis"
            self._fill_inputs({**self.PRESETS[self._current_preset]["colors"], **custom})
        elif theme in self.PRESETS:
            self._current_preset = theme
            self._fill_inputs(self.PRESETS[theme]["colors"])
        self._update_preset_buttons()

    def _update_preset_buttons(self) -> None:
        """Update preset button states."""
        for preset_id in self.PRESETS:
            try:
                btn = self.query_one(f"#preset-{preset_id}", Button)
                if preset_id == self._current_preset:
                    btn.add_class("active")
                else:
                    btn.remove_class("active")
            except Exception:
                pass

    def _effective_colors(self) -> dict:
        """Preset colours with the (valid) typed overrides applied."""
        colors = dict(self.PRESETS[self._current_preset]["colors"])
        for key, raw in self._custom_colors.items():
            ok = normalize_color(raw)
            if ok:
                colors[key] = ok
        return colors

    def _status(self, message: str, style: str = "") -> None:
        self.query_one("#theme-preview", RichLog).write(Text(message, style=style))

    def _update_preview(self) -> None:
        """Update the live preview (it ignored the typed colours before)."""
        log = self.query_one("#theme-preview", RichLog)
        log.clear()

        colors = self._effective_colors()
        name = self.PRESETS[self._current_preset]["name"]
        if self._custom_colors:
            name += " + custom colours"

        log.write(Text(f"Theme: {name}", style=f"bold {colors['primary']}"))
        log.write(Text(""))
        for label, key in (("Primary", "primary"), ("Secondary", "secondary"), ("Accent", "accent"),
                           ("Success", "success"), ("Warning", "warning"), ("Error", "error")):
            log.write(Text(f"████████ {label}  {colors[key]}", style=colors[key]))
        log.write(Text(""))
        for label, key in (("background", "background"), ("surface", "surface"), ("panel", "panel")):
            log.write(Text(f" Text on the {label} colour ", style=f"{colors['foreground']} on {colors[key]}"))
        for key, raw in self._custom_colors.items():
            if not normalize_color(raw):
                log.write(Text(f"! {key}: {raw!r} is not a valid colour - ignored", style="yellow"))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id

        if bid == "theme-back-btn":
            self.action_close()
        elif bid.startswith("preset-"):
            preset_id = bid[7:]
            if preset_id in self.PRESETS:
                self._current_preset = preset_id
                self._load_preset_colors(preset_id)
                self._update_preset_buttons()
                self._update_preview()

        elif bid == "save-btn":
            self.save_theme()
        elif bid == "reset-btn":
            self.reset_theme()
        elif bid == "export-btn":
            self.export_theme()
        elif bid == "import-btn":
            self.import_theme()

    def on_input_changed(self, event: Input.Changed) -> None:
        input_id = event.input.id or ""
        if not input_id.startswith("color-"):
            return
        color_key = input_id[6:]
        if color_key not in THEME_COLOR_KEYS:
            return
        preset_value = self.PRESETS[self._current_preset]["colors"][color_key]
        value = event.value.strip()
        # Programmatic fills (clicking a preset) must not count as "custom" colours.
        if value and value.lower() != preset_value.lower():
            self._custom_colors[color_key] = value
        else:
            self._custom_colors.pop(color_key, None)
        self._update_preview()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "import-path":
            path = os.path.expanduser(event.value.strip())
            event.input.display = False
            event.input.value = ""
            if path:
                self._import_from(path)

    def _fill_inputs(self, colors: dict) -> None:
        """Put colours into the colour boxes."""
        for color_key in THEME_COLOR_KEYS:
            if color_key in colors:
                try:
                    inp = self.query_one(f"#color-{color_key}", Input)
                    inp.value = colors[color_key]
                    inp.placeholder = colors[color_key]
                except Exception:
                    pass

    def _load_preset_colors(self, preset_id: str) -> None:
        """Load preset colors into inputs."""
        self._custom_colors = {}
        self._fill_inputs(self.PRESETS[preset_id]["colors"])

    def _apply_theme(self, name: str) -> None:
        """Apply a registered theme app-wide."""
        if getattr(self.app, "theme", None) == name:
            # A re-registered theme under the SAME name does not restyle anything (the reactive
            # sees no change), so switch away first.
            self.app.theme = "dark" if name != "dark" else "light"
        self.app.set_theme(name)

    def save_theme(self) -> None:
        """Save and apply the theme. Typed colours are now applied via a real Textual Theme: they
        used to be written to an unused config key and a web-style .css file nothing reads, while
        the message claimed "Theme applied and saved!"."""
        bad = [k for k, v in self._custom_colors.items() if not normalize_color(v)]
        if bad:
            self._status(f"✗ Invalid colour in: {', '.join(bad)} - fix or clear them first", "bold red")
            return

        config = load_config()
        if self._custom_colors:
            full = self._effective_colors()
            try:
                self.app.register_theme(build_custom_theme(full))
            except Exception as e:
                self._status(f"✗ Could not build the theme: {e}", "bold red")
                return
            config["custom_colors"] = full
            config["custom_base"] = self._current_preset
            target = CUSTOM_THEME_NAME
        else:
            config.pop("custom_colors", None)
            config.pop("custom_base", None)
            target = self._current_preset
        config["theme"] = target
        save_config(config)

        self._apply_theme(target)
        what = "custom theme" if target == CUSTOM_THEME_NAME else self.PRESETS[target]["name"]
        self._status(f"\n✓ {what} applied and saved", "bold green")

    def reset_theme(self) -> None:
        """Back to the default theme (and forget the custom colours)."""
        self._current_preset = "jarvis"
        self._load_preset_colors("jarvis")
        self._update_preset_buttons()
        config = load_config()
        config.pop("custom_colors", None)
        config.pop("custom_base", None)
        config["theme"] = "jarvis"
        save_config(config)
        self._apply_theme("jarvis")
        self._update_preview()
        self._status("✓ Reset to the default theme", "bold green")

    def export_theme(self) -> None:
        """Export theme to JSON file."""
        import datetime
        theme_data = {
            "name": self.PRESETS[self._current_preset]["name"],
            "preset": self._current_preset,
            "colors": self._effective_colors(),
        }
        filename = f"theme_{self._current_preset}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(theme_data, f, indent=2)
        except OSError as e:     # read-only working directory used to crash the app here
            self._status(f"✗ Export failed: {e}", "bold red")
            return
        self._status(f"\n✓ Theme exported to {os.path.abspath(filename)}", "bold green")

    def import_theme(self) -> None:
        """Ask for the path of an exported theme."""
        box = self.query_one("#import-path", Input)
        box.value = ""
        box.display = True
        box.focus()

    def _import_from(self, path: str) -> None:
        try:
            with open(path, "r") as f:
                data = json.load(f)
            colors = data.get("colors", data) if isinstance(data, dict) else {}
        except (OSError, ValueError) as e:
            self._status(f"✗ Import failed: {e}", "bold red")
            return
        wanted = {}
        for key in THEME_COLOR_KEYS:
            ok = normalize_color(colors.get(key)) if isinstance(colors, dict) else None
            if ok:
                wanted[key] = ok
        if not wanted:
            self._status("✗ No usable colours found in that file", "bold red")
            return
        preset = data.get("preset") if isinstance(data, dict) else None
        if preset in self.PRESETS:
            self._current_preset = preset
            self._update_preset_buttons()
        self._fill_inputs(wanted)
        self._status(f"✓ Imported {len(wanted)} colour(s) - press Save Theme to apply them", "bold green")

    def action_close(self) -> None:
        self.app.pop_screen()


def register_plugin():
    """Register the Theme Customizer app plugin."""
    from plugins.base import AppPlugin, AppMetadata
    
    metadata = AppMetadata(
        id="themecustomizer",
        name="Theme Customizer",
        description="Customize and create themes",
        category="System",
        icon="\uf1fc",
        screen_class="plugins.apps.themecustomizer.ThemeCustomizerScreen",
    )
    return AppPlugin(metadata)


PLUGIN = register_plugin()