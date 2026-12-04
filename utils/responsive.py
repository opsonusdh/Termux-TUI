"""Terminal-size responsive primitives shared by Termux-TUI screens."""
from textual.screen import Screen


class ResponsiveScreen(Screen):
    """Apply layout classes from the real terminal size after every resize.

    Textual 8.2's CSS parser has no media-query support. Keeping the size
    detection here lets each screen use ordinary, testable class selectors.
    """

    def _update_layout_classes(self) -> None:
        width, height = self.size
        self.set_class(width <= 70, "layout-medium")
        self.set_class(width <= 50, "layout-compact")
        self.set_class(width <= 45, "layout-narrow")
        self.set_class(height <= 30, "layout-short")

    def _on_mount(self, event) -> None:
        super()._on_mount(event)
        self._update_layout_classes()

    def on_resize(self) -> None:
        self._update_layout_classes()
