import asyncio
from textual.app import App
from utils.constants import CSS_MAIN
from utils.themes import THEMES
from utils.apps import music_player as mp

class Harness(App):
    CSS = CSS_MAIN
    def __init__(self, screen):
        super().__init__(); self.s = screen
        for t in THEMES: self.register_theme(t)
    def on_mount(self):
        self.push_screen(self.s)
    def _handle_exception(self, error):
        print("HANDLE_EXCEPTION:", type(error).__name__, error)
        super()._handle_exception(error)

mp.MusicPlayerScreen.on_mount = lambda self: None

crashed = []
async def main():
    s = mp.MusicPlayerScreen()
    app = Harness(s)
    async with app.run_test(size=(80,24)) as pilot:
        await pilot.pause()
        await pilot.pause(1.5)          # let at least one tick run while mounted
        print("before dismiss track:", str(s.query_one('#mp-track').render()))
        await pilot.click("#mp-back")   # dismiss screen; tick workers NOT cancelled
        await pilot.pause(1.5)          # next tick queries removed widgets
    crashed.append(app.is_running)

asyncio.run(main())
print("app_is_running_after:", crashed[0] if crashed else None)
