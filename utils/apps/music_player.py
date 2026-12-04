from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Static, Input, Switch
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual import work
import os
import random

from utils.apps.app_utils.music_player_utils import (
    DEFAULT_MUSIC_DIRS, MUSIC_PLAYER_CSS, MUSIC_PLAYER_SETTING_CSS,
    load_music_config, mp_info, mp_run, mp_run_checked, save_music_config, scan_music
)
from utils.helpers import to_mmss, load_config

class MusicPlayerSettingsScreen(Screen):

    CSS = MUSIC_PLAYER_SETTING_CSS
    BINDINGS = [("escape", "back", "Back")]

    def __init__(self, config, on_save):
        super().__init__()
        self._config = load_music_config()
        self._config.update(config or {})
        self._config["music_dirs"] = list(dict.fromkeys(
            self._config.get("music_dirs", DEFAULT_MUSIC_DIRS)
        ))
        self._main_config = load_config()
        self._on_save = on_save
        self._selected_dir = None
        self._dir_button_ids = {}
        self._dir_button_paths = {}
        self._next_dir_id = 0

    def _make_dir_button(self, path):
        tag = f"setdir-{self._next_dir_id}"
        self._next_dir_id += 1
        self._dir_button_ids[path] = tag
        self._dir_button_paths[tag] = path
        return Button(f"   {path}", classes="set-dir-btn", id=tag)

    def _close_settings(self):
        self._on_save(self._config)
        self.dismiss()

    def action_back(self):
        self._close_settings()

    def compose(self) -> ComposeResult:
        with Horizontal(id="set-header"):
            yield Static("◈  SETTINGS  ◈", id="set-title")
            yield Button("✕ Close", id="set-close")

        with VerticalScroll(id="set-scroll"):
            yield Static("▸ SCAN FOLDERS", classes="set-section")
            for d in self._config.get("music_dirs", DEFAULT_MUSIC_DIRS):
                yield self._make_dir_button(d)
            with Horizontal(id="add-or-delete"):
                yield Button("+ Add Folder", id="set-add-dir")
                yield Button("- Delete", id="set-delete-dir")
            yield Input(placeholder="Enter full path...", id="set-dir-input")

            yield Static("▸ PLAYBACK MODE", classes="set-section")
            with Horizontal(id="set-mode-row"):
                yield Button("➡ Sequential", id="setmode-sequential",
                             classes="mode-btn" + (" active" if self._config.get("music_mode") == "sequential" else ""))
                yield Button("󰒟 Shuffle",   id="setmode-shuffle",
                             classes="mode-btn" + (" active" if self._config.get("music_mode") == "shuffle" else ""))
                yield Button("󰑖 Repeat",    id="setmode-repeat",
                             classes="mode-btn" + (" active" if self._config.get("music_mode") == "repeat" else ""))

            yield Static("▸ BEHAVIOUR", classes="set-section")
            with Horizontal(id="set-stop-row"):
                yield Static("Stop music when closing player", id="set-stop-label")
                yield Switch(value=self._config.get("music_stop_on_close", False),
                             id="set-stop-switch")
    
    def on_mount(self):
        self.app.set_theme(self._main_config.get("theme", "jarvis"))
            
    def on_button_pressed(self, event: Button.Pressed):
        bid = str(event.button.id)
        if bid == "set-close":
            self._close_settings()
        elif bid == "set-add-dir":
            inp = self.query_one("#set-dir-input", Input)
            if inp.display and inp.value.strip():
                path = inp.value.strip()
                if path not in self._config['music_dirs']:
                    self._config['music_dirs'].append(path)
                    scroll = self.query_one("#set-scroll", VerticalScroll)
                    scroll.mount(
                        self._make_dir_button(path),
                        before=self.query_one("#add-or-delete")
                    )
                inp.clear()
                inp.display = False
                event.button.label = "+ Add"
            else:
                inp.display = True
                inp.focus()
                event.button.label = "✓ Confirm"
                
        elif bid.startswith("setmode-"):
            mode = bid[8:]
            self._config['music_mode'] = mode
            for m in ["sequential", "shuffle", "repeat"]:
                try:
                    self.query_one(f"#setmode-{m}").remove_class("active")
                except Exception:
                    pass
            try:
                self.query_one(f"#setmode-{mode}").add_class("active")
            except Exception:
                pass
        elif bid == "set-delete-dir":
            if self._selected_dir and self._selected_dir in self._config['music_dirs']:
                dirs = self._config['music_dirs']
                dirs.remove(self._selected_dir)
                self._config['music_dirs'] = dirs
                tag = self._dir_button_ids.pop(self._selected_dir, None)
                self._dir_button_paths.pop(tag, None)
                if tag is not None:
                    try:
                        self.query_one(f"#{tag}").remove()
                    except Exception:
                        pass
                self._selected_dir = None

        elif bid.startswith("setdir-"):
            selected = self._dir_button_paths.get(bid)
            if selected is None:
                return
            self._selected_dir = selected
            for btn in self.query(".set-dir-btn"):
                btn.remove_class("selected")
            try:
                self.query_one(f"#{bid}").add_class("selected")
            except Exception:
                pass

    def on_input_submitted(self, event: Input.Submitted):
        if event.input.id != "set-dir-input":
            return
        path = event.value.strip()
        if path and path not in self._config['music_dirs']:
            self._config['music_dirs'].append(path)
            scroll = self.query_one("#set-scroll", VerticalScroll)
            scroll.mount(
                self._make_dir_button(path),
                before=self.query_one("#add-or-delete")
            )
        event.input.clear()
        event.input.display = False
        try:
            self.query_one("#set-add-dir", Button).label = "+ Add Folder"
        except Exception:
            pass

    def on_switch_changed(self, event: Switch.Changed):
        if event.switch.id == "set-stop-switch":
            self._config['music_stop_on_close'] = event.value

class MusicPlayerScreen(Screen):

    CSS = MUSIC_PLAYER_CSS
    BINDINGS = [("escape", "back", "Back")]

    def __init__(self):
        super().__init__()
        self._config       = load_music_config()
        self._all_songs    = []
        self._current_idx  = 0
        self._pos_sec      = 0
        self._dur_sec      = 0
        self._is_playing   = False
        self._track_loaded = False
        self._poll_counter = 0
        self._nav_gen      = 0
        self._mp_closing      = False
        self._tick_timer   = None
        self._tick_worker  = None
        self._scan_worker  = None
        

    def compose(self) -> ComposeResult:
        with Horizontal(id="mp-header"):
            yield Button("← Back", id="mp-back")
            yield Static("◈  MUSIC PLAYER  ◈", id="mp-header-title")
            yield Button("≡", id="mp-settings-btn")

        with Horizontal(id="mp-searchbar"):
            yield Input(placeholder=" Search songs...", id="mp-search")

        with VerticalScroll(id="mp-results"):
            pass

        with Vertical(id="mp-main"):
            yield Static("No track loaded", id="mp-track")
            yield Static("# STOPPED",      id="mp-status")
            with Horizontal(id="mp-progress-row"):
                yield Static("0:00", id="mp-time-pos")
                yield Static("░" * 20, id="mp-bar")
                yield Static("0:00", id="mp-time-dur")
            with Horizontal(id="mp-controls"):
                yield Button("⏮ ",   id="mp-prev")
                yield Button("▶",   id="mp-playpause")
                yield Button("⏭ ",   id="mp-next")

        with Horizontal(id="mp-bottombar"):
            yield Static("", id="mp-nowplaying-bar")

    def on_mount(self):
        self._mp_closing = False
        self._start_scan()
        self._tick_timer = self.set_interval(1, self._start_tick)
        self.app.set_theme(load_config().get("theme", "jarvis"))

    def on_unmount(self):
        self._mp_closing = True
        if self._tick_timer is not None:
            self._tick_timer.stop()
        for worker in (self._tick_worker, self._scan_worker):
            if worker is not None and worker.is_running:
                worker.cancel()

    def _screen_active(self):
        return not getattr(self, "_mp_closing", False) and bool(getattr(self, "is_attached", True))

    def _start_scan(self):
        if not self._screen_active():
            return
        if self._scan_worker is not None and self._scan_worker.is_running:
            self._scan_worker.cancel()
        self._scan_worker = self.scan_and_load()

    def _start_tick(self):
        if not self._screen_active():
            return
        if self._tick_worker is not None and self._tick_worker.is_running:
            return
        self._tick_worker = self.tick()

    def _close_player(self):
        if self._mp_closing:
            return
        self._mp_closing = True
        if self._tick_timer is not None:
            self._tick_timer.stop()
        if self._config.get("music_stop_on_close", False):
            mp_run('stop')
        save_music_config(self._config)
        self.dismiss()

    def action_back(self):
        self._close_player()

    @work(thread=True)
    def scan_and_load(self):
        if not self._screen_active():
            return
        songs = scan_music(self._config.get("music_dirs", DEFAULT_MUSIC_DIRS))
        if not self._screen_active():
            return
        self._all_songs = songs

        def update():
            if self._screen_active():
                self.query_one("#mp-nowplaying-bar", Static).update(
                    f"♫ {len(songs)} songs found"
                )
        try:
            self.app.call_from_thread(update)
        except RuntimeError:
            return


    @work(thread=True)
    def tick(self):
        if not self._screen_active():
            return
        self._poll_counter += 1
        track_name = None

        if self._poll_counter % 10 == 1:
            info = mp_info()
            if not self._screen_active():
                return
            status = info.get('status', 'stopped').lower()
            self._is_playing = (status == 'playing')
            self._track_loaded = status in {'playing', 'paused'}
            if 'position' in info:
                self._pos_sec = info['position']
            if 'duration' in info:
                self._dur_sec = info['duration']
            if 'track' in info:
                track_name = os.path.basename(info['track'])

        if self._is_playing:
            self._pos_sec += 1

        dur = max(1, self._dur_sec)
        pos = min(self._pos_sec, dur)

        def get_bar_width():
            if not self._screen_active():
                return 0
            bar_widget = self.query_one("#mp-bar", Static)
            return max(1, int(bar_widget.size.width * 0.8))
        try:
            width = self.app.call_from_thread(get_bar_width)
        except RuntimeError:
            return
        if not width:
            return

        pct = int((pos / dur) * width)
        bar = "█" * pct + "░" * (width - pct)
        pos_s = to_mmss(pos)
        dur_s = to_mmss(dur) if self._dur_sec else "0:00"
        emoji = "▶" if self._is_playing else "#"

        def update():
            if not self._screen_active():
                return
            if track_name is not None:
                self.query_one("#mp-track", Static).update(track_name)
            self.query_one("#mp-bar", Static).update(bar)
            self.query_one("#mp-time-pos", Static).update(pos_s)
            self.query_one("#mp-time-dur", Static).update(dur_s)
            self.query_one("#mp-status", Static).update(
                f"{emoji}  {'PLAYING' if self._is_playing else 'STOPPED'}"
            )
        try:
            self.app.call_from_thread(update)
        except RuntimeError:
            return

        if (
            self._screen_active()
            and self._is_playing
            and self._dur_sec > 0
            and self._pos_sec >= self._dur_sec
        ):
            self._pos_sec = 0
            self._dur_sec = 0
            self._is_playing = False
            self._track_loaded = False
            self._advance()


    def _play_idx(self, idx: int, song_list=None):
        songs = song_list if song_list is not None else self._all_songs
        if not songs or not (0 <= idx < len(songs)):
            return False
        if not self._screen_active():
            return False
        path = songs[idx]
        success, _ = mp_run_checked('play', path)
        if not self._screen_active():
            return False
        self._pos_sec      = 0
        self._dur_sec      = 0
        self._is_playing   = success
        self._track_loaded = success
        self._poll_counter = 0   # force sync next tick
        if success:
            self._current_idx = idx

        name = os.path.basename(path)
        def update_ui():
            if not self._screen_active():
                return
            self.query_one("#mp-track", Static).update(name)
            self.query_one("#mp-playpause", Button).label = "| |" if success else "▶"
            if success:
                self.query_one("#mp-status", Static).update("▶")
                self.query_one("#mp-nowplaying-bar", Static).update(f"\uf001 {name}")
            else:
                self.query_one("#mp-status", Static).update("PLAYBACK FAILED")
                self.query_one("#mp-nowplaying-bar", Static).update(f"Could not play: {name}")
        try:
            self.app.call_from_thread(update_ui)
        except RuntimeError:
            if self._screen_active():
                update_ui()
        return success
        

    def _advance(self):
        n    = len(self._all_songs)
        mode = self._config.get("music_mode", "sequential")
        if n == 0:
            return
        if mode == "repeat":
            idx = self._current_idx
        elif mode == "shuffle":
            idx = random.randint(0, n - 1)
        else:
            idx = (self._current_idx + 1) % n
        self._play_idx(idx)

    def _next_idx(self):
        n    = len(self._all_songs)
        mode = self._config.get("music_mode", "sequential")
        if n == 0:
            return -1
        if mode == "shuffle":
            return random.randint(0, n - 1)
        return (self._current_idx + 1) % n

    def _prev_idx(self):
        n    = len(self._all_songs)
        mode = self._config.get("music_mode", "sequential")
        if n == 0:
            return -1
        if mode == "shuffle":
            return random.randint(0, n - 1)
        return (self._current_idx - 1) % n

    def on_input_changed(self, event: Input.Changed):
        if event.input.id != "mp-search":
            return
        q = event.value.strip().lower()
        results = self.query_one("#mp-results", VerticalScroll)

        if not q:
            results.remove_class("visible")
            results.remove_children()
            return

        filtered = [s for s in self._all_songs
                    if q in os.path.basename(s).lower()]
        results.remove_children()
        self._nav_gen += 1
        gen = self._nav_gen
        for i, path in enumerate(filtered):
            results.mount(Button(
                f"    {os.path.basename(path)}",
                id=f"mpres-{gen}-{i}",
                classes="mp-result"
            ))
        results.add_class("visible")
        self._search_results = filtered

    def on_input_submitted(self, event: Input.Submitted):
        if event.input.id == "mp-search":
            results = self.query_one("#mp-results", VerticalScroll)
            results.remove_class("visible")
            results.remove_children()
            event.input.clear()

    def on_button_pressed(self, event: Button.Pressed):
        bid = str(event.button.id)

        if bid == "mp-back":
            self._close_player()

        elif bid == "mp-settings-btn":
            def on_save(cfg):
                self._config = cfg
                save_music_config(cfg)
                self._start_scan()
            self.app.push_screen(MusicPlayerSettingsScreen(self._config, on_save))

        elif bid == "mp-playpause":
            if self._is_playing:
                success, _ = mp_run_checked('pause')
                if not success:
                    self.query_one("#mp-status", Static).update("PAUSE FAILED")
                    return
                self._is_playing = False
                event.button.label = "▶"
                self.query_one("#mp-status", Static).update("| |")
            elif self._track_loaded:
                success, _ = mp_run_checked('play')
                if not success:
                    self.query_one("#mp-status", Static).update("RESUME FAILED")
                    return
                self._is_playing = True
                event.button.label = "| |"
                self.query_one("#mp-status", Static).update("▶  PLAYING")
            else:
                if self._all_songs:
                    self._play_idx(0)

        elif bid == "mp-prev":
            self._play_idx(self._prev_idx())

        elif bid == "mp-next":
            self._play_idx(self._next_idx())

        elif bid.startswith("mpres-"):
            idx  = int(bid.split("-")[-1])
            songs = getattr(self, '_search_results', [])
            if 0 <= idx < len(songs):
                path = songs[idx]
                try:
                    real_idx = self._all_songs.index(path)
                except ValueError:
                    real_idx = 0
                self._current_idx = real_idx
                self._play_idx(real_idx)
                results = self.query_one("#mp-results", VerticalScroll)
                results.remove_class("visible")
                results.remove_children()
                self.query_one("#mp-search", Input).clear()
