"""
Theme definitions for Termux-TUI.

Each theme is a real textual.theme.Theme -- registering these with the App
and setting `app.theme = "<name>"` re-styles every widget that references a
$variable (e.g. `color: $primary;`) automatically. Screens/widgets should
prefer these variables over hardcoded colors so new themes don't require
hand-editing CSS in every file: define the theme once here, use $variables
everywhere else.
"""

from textual.theme import Theme

THEMES = [
    Theme(
        name="jarvis",
        primary="#00ffff",
        secondary="#00ff41",
        accent="#ff00ff",
        warning="#ffaa00",
        error="#ff0000",
        success="#00ff41",
        foreground="#00ffff",
        background="#0a0a0f",
        surface="#050510",
        panel="#050510",
        boost="#080818",
        dark=True,
        variables={
            "text-muted": "#444466",
            "primary-darken-3": "#1a1a3e",
        },
    ),
    Theme(
        name="dark",
        primary="#5b8dd9",
        secondary="#8899aa",
        accent="#61afef",
        warning="#e5c07b",
        error="#e06c75",
        success="#98c379",
        foreground="#dcdfe4",
        background="#1e1e1e",
        surface="#252526",
        panel="#2d2d30",
        dark=True,
    ),
    Theme(
        name="light",
        primary="#1a5fb4",
        secondary="#6b7280",
        accent="#2563eb",
        warning="#b45309",
        error="#dc2626",
        success="#16a34a",
        foreground="#1f2937",
        background="#f5f5f7",
        surface="#ffffff",
        panel="#e8e8ec",
        dark=False,
    ),
    Theme(
        name="dracula",
        primary="#bd93f9",
        secondary="#ff79c6",
        accent="#8be9fd",
        warning="#ffb86c",
        error="#ff5555",
        success="#50fa7b",
        foreground="#f8f8f2",
        background="#282a36",
        surface="#21222c",
        panel="#44475a",
        dark=True,
    ),
    Theme(
        name="nord",
        primary="#88c0d0",
        secondary="#81a1c1",
        accent="#5e81ac",
        warning="#ebcb8b",
        error="#bf616a",
        success="#a3be8c",
        foreground="#d8dee9",
        background="#2e3440",
        surface="#3b4252",
        panel="#434c5e",
        dark=True,
    ),
    Theme(
        name="solarized-dark",
        primary="#268bd2",
        secondary="#2aa198",
        accent="#6c71c4",
        warning="#b58900",
        error="#dc322f",
        success="#859900",
        foreground="#839496",
        background="#002b36",
        surface="#073642",
        panel="#0a4552",
        dark=True,
    ),
    Theme(
        name="gruvbox",
        primary="#85A598",
        secondary="#A89A85",
        warning="#fabd2f",
        error="#fb4934",
        success="#b8bb26",
        accent="#fabd2f",
        foreground="#fbf1c7",
        background="#282828",
        surface="#3c3836",
        panel="#504945",
        dark=True,
    ),
    Theme(
        name="monokai",
        primary="#f92672",
        secondary="#a6e22e",
        accent="#66d9ef",
        warning="#fd971f",
        error="#ff5555",
        success="#a6e22e",
        foreground="#f8f8f2",
        background="#272822",
        surface="#2d2e27",
        panel="#3e3d32",
        dark=True,
    ),
]

THEME_NAMES = [t.name for t in THEMES]

THEMES_BY_NAME = {t.name: t for t in THEMES}

# The Theme fields a user can edit in the Theme Customizer.
THEME_COLOR_KEYS = [
    "primary", "secondary", "accent", "success", "warning", "error",
    "foreground", "background", "surface", "panel",
]

CUSTOM_THEME_NAME = "custom"


def theme_colors(theme: Theme) -> dict:
    """The editable colours of a Theme as a plain dict."""
    return {k: getattr(theme, k) for k in THEME_COLOR_KEYS}


def build_custom_theme(colors: dict, name: str = CUSTOM_THEME_NAME) -> Theme:
    """Build a real textual Theme from user-chosen colours (missing keys come from Jarvis)."""
    merged = theme_colors(THEMES_BY_NAME["jarvis"])
    merged.update({k: v for k, v in (colors or {}).items() if k in THEME_COLOR_KEYS and v})
    try:
        from textual.color import Color
        dark = Color.parse(merged["background"]).brightness < 0.5
    except Exception:
        dark = True
    return Theme(name=name, dark=dark, **merged)
