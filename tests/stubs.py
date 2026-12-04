"""Stand-ins for textual / rich so the project's own code can be IMPORTED AND EXECUTED in a sandbox
that has no network (so no real Textual). Only the project's logic is exercised, not Textual."""
import sys, types, re, importlib.abc, importlib.machinery

class _Meta(type):
    def __getattr__(cls, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return _Dummy()

class _Dummy(metaclass=_Meta):
    """Subclassable, callable, attribute-tolerant universal stand-in."""
    def __new__(cls, *a, **k):
        if len(a) == 1 and callable(a[0]) and not k and not isinstance(a[0], type):
            return a[0]                      # bare decorator usage: @work
        return super().__new__(cls)
    def __init__(self, *a, **k):
        self._args, self._kw = a, k
    def __call__(self, *a, **k):
        if len(a) == 1 and callable(a[0]) and not k:
            return a[0]                      # decorator with arguments: @work(thread=True)
        return _Dummy()
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return _Dummy()
    def __class_getitem__(cls, item): return cls
    def __or__(self, other): return self
    def __ror__(self, other): return self
    def __iter__(self): return iter(())
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __bool__(self): return True

class FakeText:
    """Just enough of rich.text.Text: literal text + remembered style."""
    def __init__(self, text="", style="", *a, **k):
        self.plain = str(text); self.style = style; self.spans = []
    def append(self, text, style=None):
        self.plain += str(text); self.spans.append((str(text), style)); return self
    def __str__(self): return self.plain
    def __repr__(self): return f"Text({self.plain!r}, {self.style!r})"
    @classmethod
    def from_markup(cls, s, **k): return cls(s)

class FakeTheme:
    """Same constructor surface as textual.theme.Theme (a dataclass)."""
    def __init__(self, name, primary, secondary=None, warning=None, error=None, success=None, accent=None,
                 foreground=None, background=None, surface=None, panel=None, boost=None, dark=True,
                 luminosity_spread=0.15, text_alpha=0.95, variables=None):
        self.name, self.primary, self.secondary, self.warning, self.error = name, primary, secondary, warning, error
        self.success, self.accent, self.foreground, self.background = success, accent, foreground, background
        self.surface, self.panel, self.boost, self.dark = surface, panel, boost, dark

class FakeColor:
    NAMES = {"red": "#ff0000", "green": "#008000", "blue": "#0000ff", "white": "#ffffff", "black": "#000000",
             "cyan": "#00ffff", "magenta": "#ff00ff", "yellow": "#ffff00", "orange": "#ffa500"}
    def __init__(self, r, g, b): self.r, self.g, self.b = r, g, b
    @classmethod
    def parse(cls, text):
        t = str(text).strip().lower()
        t = cls.NAMES.get(t, t)
        m = re.fullmatch(r"#([0-9a-f]{6})", t)
        if not m:
            raise ValueError(f"cannot parse colour {text!r}")      # real Textual: ColorParseError
        v = m.group(1)
        return cls(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))
    @property
    def hex(self): return f"#{self.r:02x}{self.g:02x}{self.b:02x}"
    @property
    def brightness(self): return (0.299 * self.r + 0.587 * self.g + 0.114 * self.b) / 255

def fake_escape(s):
    return re.sub(r"(\\*)(\[[a-z#/@][^[]*?])", lambda m: f"{m.group(1)}{m.group(1)}\\{m.group(2)}", s)

class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    ROOTS = {"textual", "rich", "tomli", "speedtest"}
    BLOCK = {"textual.content"}   # forces plain() onto its rich-Text fallback (= Textual < 2.0 behaviour)
    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.BLOCK:
            raise ModuleNotFoundError(fullname)
        if fullname.split(".")[0] in self.ROOTS:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None
    def create_module(self, spec):
        mod = types.ModuleType(spec.name)
        mod.__path__ = []
        def __getattr__(attr, _mod=mod):
            if attr.startswith("__"):
                raise AttributeError(attr)
            cls = type(attr, (_Dummy,), {})
            setattr(_mod, attr, cls)
            return cls
        mod.__getattr__ = __getattr__
        return mod
    def exec_module(self, module):
        if module.__name__ == "rich.text":
            module.Text = FakeText
        elif module.__name__ == "rich.markup":
            module.escape = fake_escape
        elif module.__name__ == "textual.theme":
            module.Theme = FakeTheme
        elif module.__name__ == "textual.color":
            module.Color = FakeColor

def install():
    if not any(isinstance(f, _Finder) for f in sys.meta_path):
        sys.meta_path.insert(0, _Finder())

class FakeWidget:
    """Records everything the code does to a widget."""
    def __init__(self, **attrs):
        self.calls = []; self.writes = []; self.value = ""; self.display = True; self.disabled = False
        self.__dict__.update(attrs)
    def write(self, x, *a, **k): self.writes.append(x); self.calls.append(("write", x))
    def write_line(self, x, *a, **k): self.writes.append(x); self.calls.append(("write_line", x))
    def update(self, x="", *a, **k): self.calls.append(("update", x)); self.last = x
    def clear(self, *a, **k): self.calls.append(("clear",)); self.writes = [] if hasattr(self, "writes") else None; return self
    def focus(self, *a, **k): self.calls.append(("focus",))
    def add_row(self, *a, **k): self.calls.append(("add_row", a, k))
    def mount(self, *a, **k): self.calls.append(("mount", a, k))
    def remove_children(self, *a, **k): self.calls.append(("remove_children",))
    def add_class(self, *a): self.calls.append(("add_class", a))
    def remove_class(self, *a): self.calls.append(("remove_class", a))
    def scroll_to(self, *a, **k): self.calls.append(("scroll_to", a, k))
    def __getattr__(self, name):
        if name.startswith("__"): raise AttributeError(name)
        return lambda *a, **k: self.calls.append((name, a, k))

class FakeApp:
    """call_from_thread runs the callback immediately, like the UI thread would."""
    def __init__(self):
        self.log = []; self.theme = "jarvis"; self.registered = []; self.pushed = []; self.notified = []
    def call_from_thread(self, fn, *a, **k):
        self.log.append(("cft", getattr(fn, "__name__", str(fn)))); return fn(*a, **k)
    def call_later(self, fn, *a, **k): self.log.append(("call_later", getattr(fn, "__name__", str(fn)))); return True
    def pop_screen(self): self.log.append("pop_screen")
    def push_screen(self, s, *a, **k): self.pushed.append(s); self.log.append(("push_screen", type(s).__name__))
    def notify(self, msg, **k): self.notified.append((msg, k))
    def register_theme(self, t): self.registered.append(t)
    def set_theme(self, name): self.log.append(("set_theme", name)); self.theme = name
    def show_tab(self, tab): self.log.append(("show_tab", tab))
    def __getattr__(self, name):
        if name.startswith("__"): raise AttributeError(name)
        return lambda *a, **k: self.log.append((name, a, k))

def wire(screen, widgets: dict, app=None):
    """Give a screen instance a fake DOM (id -> FakeWidget) and a FakeApp."""
    screen.app = app or FakeApp()
    def query_one(selector, kind=None):
        key = selector.lstrip("#")
        if key not in widgets:
            widgets[key] = FakeWidget()
        return widgets[key]
    screen.query_one = query_one
    screen.query = lambda *a, **k: []
    return screen
