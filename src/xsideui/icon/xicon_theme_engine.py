"""Live QIcon engine for theme-aware XIcon rendering."""

from ..utils.qt_compat import (
    QIcon,
    QIconEngine,
    QPixmap,
    QSize,
)
from ..theme import theme_manager
from .xicon_engine import XIconEngine
from .xicon_theme import xicon_theme_adapter


_DEFAULT_COLOR_VALUES = {
    "",
    "text.primary",
    "icon.default",
}


def _color_value(color) -> str:
    if color is None:
        return ""
    if hasattr(color, "value"):
        return str(color.value).lower()
    return str(color).lower()


def _is_default_color(color) -> bool:
    return _color_value(color) in _DEFAULT_COLOR_VALUES


class XIconThemeEngine(QIconEngine):
    """QIconEngine that resolves an XIcon's color at paint time."""

    def __init__(
        self,
        name: str,
        size: int,
        raw_color,
        theme_aware: bool = True,
        rotation: float = 0,
        flip_h: bool = False,
        flip_v: bool = False,
    ):
        super().__init__()
        self._name = name
        self._size = max(1, int(size))
        self._raw_color = raw_color
        self._theme_aware = bool(theme_aware)
        self._rotation = rotation
        self._flip_h = bool(flip_h)
        self._flip_v = bool(flip_v)

    def clone(self):
        return XIconThemeEngine(
            self._name,
            self._size,
            self._raw_color,
            self._theme_aware,
            self._rotation,
            self._flip_h,
            self._flip_v,
        )

    def key(self) -> str:
        return (
            f"xsideui:{self._name}:{self._size}:{_color_value(self._raw_color)}:"
            f"{self._theme_aware}:{self._rotation}:{self._flip_h}:{self._flip_v}:"
            f"{theme_manager.theme_revision}"
        )

    def _resolve_color(self, mode) -> str:
        if self._theme_aware and _is_default_color(self._raw_color):
            if mode == QIcon.Disabled:
                return theme_manager.semantic_color(
                    "icon.disabled", theme_manager.color("text.disabled")
                )
            if mode in (QIcon.Active, QIcon.Selected):
                return theme_manager.semantic_color(
                    "icon.active", theme_manager.color("primary")
                )
        return xicon_theme_adapter.resolve_color(
            self._raw_color, self._theme_aware
        )

    def _pixmap(self, size: int, mode, dpr: float) -> QPixmap:
        color = self._resolve_color(mode)
        pixmap = XIconEngine.create_pixmap(
            self._name,
            max(1, int(size)),
            color,
            self._rotation,
            self._flip_h,
            self._flip_v,
            max(0.1, float(dpr)),
        )
        return pixmap if pixmap is not None else QPixmap()

    def paint(self, painter, rect, mode, state):
        dpr = 1.0
        try:
            dpr = float(painter.device().devicePixelRatioF() or 1.0)
        except (AttributeError, TypeError):
            pass
        size = max(1, int(round(min(rect.width(), rect.height()))))
        pixmap = self._pixmap(size, mode, dpr)
        if not pixmap.isNull():
            painter.drawPixmap(rect, pixmap)

    def pixmap(self, size: QSize, mode, state) -> QPixmap:
        # QIcon applies the requested DPR itself. Returning a 1.0 pixmap here
        # keeps the logical size correct for both Qt5 and Qt6.
        return self._pixmap(max(1, int(size.width())), mode, 1.0)

    def scaledPixmap(self, size: QSize, mode, state, scale) -> QPixmap:
        # Qt 6.8 起 QIcon 会优先调用本方法取"已按 DPR 栅格化"的位图，
        # 但传入的 size 仍是逻辑尺寸，物理像素要自己乘 scale，
        # 返回后由 QIcon 设置 devicePixelRatio。忽略 scale 会导致高 DPI
        # 下图标先按 1x 渲染再被拉伸，边缘发虚。
        pixels = max(1, int(round(size.width() * max(0.1, float(scale)))))
        return self._pixmap(pixels, mode, 1.0)


__all__ = ["XIconThemeEngine"]
