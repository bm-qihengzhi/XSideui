"""Per-widget background overrides for XSideUI surfaces."""

from ..utils.qt_compat import QColor, QWidget

TOKEN_BACKGROUNDS = ("surface", "canvas", "transparent")


def _css_color(value) -> str:
    color = QColor(value)
    if not color.isValid():
        raise ValueError(f"invalid background color: {value!r}")
    if color.alpha() == 255:
        return color.name()
    return (
        f"rgba({color.red()}, {color.green()}, {color.blue()}, "
        f"{color.alphaF():.3f})"
    )


class BackgroundController:
    """Apply token or explicit background colors to a widget target."""

    def __init__(self, owner, target, selector):
        self.owner = owner
        self.target = target
        self.selector = selector
        self._value = None
        self._original_style = target.styleSheet()

    def _repolish(self):
        self.target.style().unpolish(self.target)
        self.target.style().polish(self.target)
        QWidget.update(self.target)

    def set(self, value):
        self._value = value
        if value is None:
            self.target.setProperty("bgMode", "")
            self.target.setStyleSheet(self._original_style)
            self._repolish()
            return

        text = str(value).strip()
        mode = text.lower()
        if mode in TOKEN_BACKGROUNDS:
            self.target.setProperty("bgMode", mode)
            self.target.setStyleSheet(self._original_style)
            self._repolish()
            return

        css_color = _css_color(value)
        self.target.setProperty("bgMode", "custom")
        custom = f"{self.selector} {{ background-color: {css_color}; }}"
        style = self._original_style
        if style:
            style = style + "\n" + custom
        else:
            style = custom
        self.target.setStyleSheet(style)
        self._repolish()

    def value(self):
        return self._value


class BackgroundMixin:
    """Shared ``background`` API for widgets that own a surface."""

    _bg_controller = None

    def _init_background(self, value=None, target=None, selector=None):
        self._bg_controller = BackgroundController(
            self,
            target if target is not None else self,
            selector or "*",
        )
        self._bg_controller.set(value)

    def set_background(self, value):
        if self._bg_controller is None:
            raise RuntimeError("background controller is not initialized")
        self._bg_controller.set(value)
        return self

    def background(self):
        if self._bg_controller is None:
            return None
        return self._bg_controller.value()


__all__ = ["BackgroundController", "BackgroundMixin", "TOKEN_BACKGROUNDS"]
