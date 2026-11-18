"""Navigation Bar Component 导航栏组件

简单高效的侧边导航栏，支持图标切换、悬停动画、主题切换和主题化 tooltip。
"""

from typing import Optional

from ..utils.qt_compat import (
    QFrame, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    Qt, Signal, QSize, QRectF, QRect, QPoint,
    QPainter, QPainterPath, QColor, QTimer, QEvent,
    QPropertyAnimation, QEasingCurve, Property, QSizePolicy,
    QGuiApplication, QIcon,
)
from ..utils.border import alpha_color, snap_rect
from ..icon import XIcon
from ..theme import theme_manager
from ..i18n import XI18N


# 导轨
_RAIL_PADDING = 4
_DEFAULT_RAIL_WIDTH = 48
_ITEM_MIN_HEIGHT = 40

# hover / selected
_TILE_RADIUS = 8
_TILE_MAX = 40
_HOVER_DURATION = 120
_SELECTED_DURATION = 150

# tooltip
_TOOLTIP_DELAY = 300
_TOOLTIP_FADE_IN = 120
_TOOLTIP_FADE_OUT = 80


class NavItem(QWidget):
    """导航项：居中方形 tile + 图标，hover/selected 不再跟随 item 矩形。"""

    clicked = Signal()
    tooltip_requested = Signal(object)
    tooltip_hidden = Signal(object)

    def __init__(self, icon_name, text=None, icon_size=18, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.icon_size = int(icon_size)
        self._text_key = text
        self._translated_text = None
        self._is_selected = False
        self._is_hovered = False
        self._hover_progress = 0.0
        self._select_progress = 0.0

        self.setObjectName("navitem")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(self._row_height())

        self._hover_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_anim.setDuration(_HOVER_DURATION)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._select_anim = QPropertyAnimation(self, b"selectProgress", self)
        self._select_anim.setDuration(_SELECTED_DURATION)
        self._select_anim.setEasingCurve(QEasingCurve.OutCubic)

        if self._text_key:
            self.retranslateUi()

    def _get_hover_progress(self) -> float:
        return self._hover_progress

    def _set_hover_progress(self, value: float):
        self._hover_progress = max(0.0, min(1.0, float(value)))
        self.update()

    hoverProgress = Property(float, _get_hover_progress, _set_hover_progress)

    def _get_select_progress(self) -> float:
        return self._select_progress

    def _set_select_progress(self, value: float):
        self._select_progress = max(0.0, min(1.0, float(value)))
        self.update()

    selectProgress = Property(float, _get_select_progress, _set_select_progress)

    def _row_height(self) -> int:
        return max(_ITEM_MIN_HEIGHT, self.icon_size + 18)

    def tile_size(self) -> float:
        """当前居中方形 tile 的尺寸"""
        cap = float(max(_TILE_MAX, self.icon_size + 8))
        return max(0.0, min(float(self.width()), cap))

    def tooltip_text(self) -> str:
        return self._translated_text or ""

    def retranslateUi(self):
        if not self._text_key:
            self._translated_text = None
            self.setAccessibleName("")
            return
        self._translated_text = XI18N.x_tr(self._text_key)
        self.setAccessibleName(self._translated_text)

    def changeEvent(self, event):
        if event.type() == QEvent.LanguageChange:
            self.retranslateUi()
        elif event.type() == QEvent.EnabledChange:
            if not self.isEnabled():
                self._is_hovered = False
                self._animate(self._hover_anim, self._hover_progress, 0.0)
                self.tooltip_hidden.emit(self)
            self.update()
        super().changeEvent(event)

    def set_icon_size(self, size):
        self.icon_size = int(size)
        self.setFixedHeight(self._row_height())
        self.updateGeometry()
        self.update()
        return self

    def setSelected(self, selected: bool):
        if self._is_selected == selected:
            return
        self._is_selected = selected
        self._animate(
            self._select_anim,
            self._select_progress,
            1.0 if selected else 0.0,
        )
        self.update()

    @staticmethod
    def _animate(anim: QPropertyAnimation, current: float, target: float):
        anim.stop()
        anim.setStartValue(current)
        anim.setEndValue(target)
        anim.start()

    def enterEvent(self, event):
        if not self.isEnabled():
            return
        self._is_hovered = True
        self._animate(self._hover_anim, self._hover_progress, 1.0)
        if self._translated_text:
            self.tooltip_requested.emit(self)

    def leaveEvent(self, event):
        self._is_hovered = False
        self._animate(self._hover_anim, self._hover_progress, 0.0)
        self.tooltip_hidden.emit(self)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.isEnabled():
            self.clicked.emit()
            self.tooltip_hidden.emit(self)
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        width, height = self.width(), self.height()
        tile = self.tile_size()
        if tile <= 0:
            return

        dpr = self.devicePixelRatioF()
        tile_rect = snap_rect(
            QRectF((width - tile) / 2.0, (height - tile) / 2.0, tile, tile),
            dpr,
        )
        radius = min(float(_TILE_RADIUS), tile / 2.0)
        tile_path = QPainterPath()
        tile_path.addRoundedRect(tile_rect, radius, radius)

        hover = self._hover_progress
        selected = self._select_progress

        if selected > 0:
            selected_color = theme_manager.semantic_qcolor("fill.selected", theme_manager.color("primary"))
            if selected_color is not None:
                selected_color.setAlphaF(selected_color.alphaF() * selected)
                painter.fillPath(tile_path, selected_color)
        if hover > 0:
            hover_color = theme_manager.semantic_qcolor("fill.hover", theme_manager.color("text.primary"))
            if hover_color is not None:
                hover_color.setAlphaF(hover_color.alphaF() * hover)
                painter.fillPath(tile_path, hover_color)

        # 左侧选中指示条（始终位于 tile 左侧，宽导轨下也保持一致）
        if selected > 0:
            bar_height = min(18.0, max(8.0, tile * 0.45))
            bar_rect = QRectF(
                tile_rect.left() + 2.0,
                (height - bar_height) / 2.0,
                3.0,
                bar_height,
            )
            painter.setPen(Qt.NoPen)
            painter.setBrush(alpha_color(theme_manager.color("primary"), selected))
            painter.drawRoundedRect(bar_rect, 1.5, 1.5)

        if not self.icon_name:
            return

        render_size = max(8, min(self.icon_size, int(tile) - 4))
        icon_rect = QRect(
            int(round((width - render_size) / 2.0)),
            int(round((height - render_size) / 2.0)),
            render_size,
            render_size,
        )

        if not self.isEnabled():
            icon = XIcon.get(
                name=self.icon_name,
                color="text.disabled",
                size=render_size,
            ).icon()
            if icon:
                icon.paint(painter, icon_rect, Qt.AlignCenter)
            return

        active = max(hover, selected)
        normal_icon = XIcon.get(
            name=self.icon_name,
            color="text.primary",
            size=render_size,
        ).icon()
        active_icon = XIcon.get(
            name=self.icon_name,
            color="primary",
            size=render_size,
        ).icon()

        if active <= 0:
            if normal_icon:
                normal_icon.paint(painter, icon_rect, Qt.AlignCenter)
        elif active >= 1:
            if active_icon:
                active_icon.paint(painter, icon_rect, Qt.AlignCenter)
        else:
            if normal_icon:
                painter.setOpacity(1.0 - active)
                normal_icon.paint(painter, icon_rect, Qt.AlignCenter)
            if active_icon:
                painter.setOpacity(active)
                active_icon.paint(painter, icon_rect, Qt.AlignCenter)
            painter.setOpacity(1.0)


class _NavTooltip(QWidget):
    """主题化、淡入淡出的轻量 tooltip。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.ToolTip | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        self._container = QFrame(self)
        self._container.setObjectName("navTooltip")
        self._container.setAttribute(Qt.WA_StyledBackground, True)
        layout = QHBoxLayout(self._container)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(0)

        self._label = QLabel(self._container)
        self._label.setWordWrap(False)
        layout.addWidget(self._label)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._container)

        self._fade_in = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_in.setDuration(_TOOLTIP_FADE_IN)
        self._fade_in.setEasingCurve(QEasingCurve.OutCubic)

        self._fade_out = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_out.setDuration(_TOOLTIP_FADE_OUT)
        self._fade_out.setEasingCurve(QEasingCurve.OutCubic)
        self._fade_out.finished.connect(self.hide)

        self.apply_theme()

    def apply_theme(self):
        self._container.setStyleSheet(
            "QFrame#navTooltip {"
            f" background-color: {theme_manager.color('bg.surface')};"
            f" border: 1px solid {theme_manager.color('border.default')};"
            " border-radius: 6px;"
            "}"
        )
        self._label.setFont(theme_manager.get_font("size_s", "weight_regular"))
        self._label.setStyleSheet(
            f"QLabel {{ color: {theme_manager.color('text.primary')}; background: transparent; }}"
        )

    def show_for(self, text: str, anchor_rect: QRect):
        """在 anchor_rect 右侧显示 tooltip，自动避让屏幕边缘"""
        was_visible = self.isVisible()
        self._fade_in.stop()
        self._fade_out.stop()

        self._label.setText(text)
        self.adjustSize()
        width, height = self.width(), self.height()

        x = anchor_rect.right() + 8
        y = anchor_rect.center().y() - height // 2

        screen = None
        try:
            screen = QGuiApplication.screenAt(anchor_rect.center())
        except (AttributeError, TypeError):
            screen = None
        if screen is None:
            screen = QGuiApplication.primaryScreen()

        if screen is not None:
            area = screen.availableGeometry()
            if x + width > area.right():
                x = anchor_rect.left() - width - 8
            x = max(area.left() + 4, min(x, area.right() - width - 4))
            y = max(area.top() + 4, min(y, area.bottom() - height - 4))

        self.move(int(x), int(y))
        if not was_visible:
            self.setWindowOpacity(0.0)
            self.show()
            self.raise_()
            self._fade_in.setStartValue(0.0)
            self._fade_in.setEndValue(1.0)
            self._fade_in.start()
        else:
            self.setWindowOpacity(1.0)
            self.raise_()

    def hide_animated(self):
        if not self.isVisible():
            return
        self._fade_in.stop()
        self._fade_out.stop()
        self._fade_out.setStartValue(self.windowOpacity())
        self._fade_out.setEndValue(0.0)
        self._fade_out.start()

    def hide_now(self):
        self._fade_in.stop()
        self._fade_out.stop()
        self.hide()


class XNavSimple(QWidget):
    """简单高效的图标导航栏。

    视觉使用居中方形 tile，导轨宽度与 hover 形状解耦；
    无文字时提供主题化、淡入淡出的 tooltip。

    Signals:
        changed: 导航项切换信号（参数为 item_id）
    """

    changed = Signal(str)
    DEFAULT_RAIL_WIDTH = _DEFAULT_RAIL_WIDTH

    def __init__(self, icon_size=18, parent=None):
        super().__init__(parent)
        self.icon_size = int(icon_size)
        self._items = {}
        self._current_item_id = None
        self._rail_width = max(_DEFAULT_RAIL_WIDTH, self.icon_size + 12)
        self._pending_tooltip_item = None
        self._tooltip_owner = None
        self._screen_handle = None

        self._init_ui()

        self._tooltip = _NavTooltip(self)
        self._tooltip_timer = QTimer(self)
        self._tooltip_timer.setSingleShot(True)
        self._tooltip_timer.setInterval(_TOOLTIP_DELAY)
        self._tooltip_timer.timeout.connect(self._show_tooltip)

        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _init_ui(self):
        self.setObjectName("xnavsimple")
        self.setFixedWidth(self._rail_width)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.container = QFrame()
        self.container.setObjectName("container")
        root_layout.addWidget(self.container)

        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(
            _RAIL_PADDING, _RAIL_PADDING, _RAIL_PADDING, _RAIL_PADDING
        )
        self.main_layout.setSpacing(6)

        self.top_layout = QVBoxLayout()
        self.top_layout.setSpacing(6)
        self.main_layout.addLayout(self.top_layout)

        self.main_layout.addStretch(1)

        self.bottom_layout = QVBoxLayout()
        self.bottom_layout.setSpacing(6)
        self.main_layout.addLayout(self.bottom_layout)

    def showEvent(self, event):
        super().showEvent(event)
        handle = self.window().windowHandle()
        if handle is None or handle is self._screen_handle:
            return
        old = self._screen_handle
        if old is not None:
            try:
                old.screenChanged.disconnect(self._on_screen_changed)
            except (TypeError, RuntimeError):
                pass
        handle.screenChanged.connect(self._on_screen_changed)
        self._screen_handle = handle

    def rail_width(self) -> int:
        """当前导轨宽度（默认 DEFAULT_RAIL_WIDTH）"""
        return self.width()

    def hideEvent(self, event):
        self._hide_tooltip_now()
        super().hideEvent(event)

    def moveEvent(self, event):
        self._hide_tooltip_now()
        super().moveEvent(event)

    def _on_screen_changed(self, *args):
        QTimer.singleShot(100, self.refresh_ui)

    def refresh_ui(self):
        for item in self._items.values():
            item.update()
        self.update()

    def add_item(self, item_id, icon_name=None, text=None, position="top"):
        """添加导航项

        Args:
            item_id: 导航项唯一标识
            icon_name: 图标名称，支持字符串或 IconName 枚举
            text: 文案，仅用于 tooltip
            position: "top" 或 "bottom"

        Returns:
            self，支持链式调用
        """
        item = NavItem(icon_name, text, self.icon_size, self)
        item.clicked.connect(lambda: self._on_item_clicked(item_id))
        item.tooltip_requested.connect(self._on_item_tooltip_requested)
        item.tooltip_hidden.connect(self._on_item_tooltip_hidden)
        self._items[item_id] = item

        target = self.top_layout if position == "top" else self.bottom_layout
        target.addWidget(item)
        return self

    def set_current_item(self, item_id):
        """设置当前选中项"""
        if item_id not in self._items:
            return
        if self._current_item_id == item_id:
            return

        if self._current_item_id in self._items:
            self._items[self._current_item_id].setSelected(False)

        self._current_item_id = item_id
        self._items[item_id].setSelected(True)
        self._hide_tooltip_now()

    def current_item(self):
        """获取当前选中项 ID"""
        return self._current_item_id

    def _on_item_clicked(self, item_id):
        if self._current_item_id == item_id:
            return

        if self._current_item_id in self._items:
            self._items[self._current_item_id].setSelected(False)

        self._current_item_id = item_id
        self._items[item_id].setSelected(True)
        self._hide_tooltip_now()
        self.changed.emit(item_id)

    def set_icon_size(self, size):
        """更新图标尺寸

        只在图标放不下时加宽导轨，导轨当前宽度不会被缩小，
        因此 hover tile 始终是居中的正方形。
        """
        try:
            self.icon_size = int(size)
        except (TypeError, ValueError):
            return self

        required = max(24, self.icon_size + 12)
        if self.width() < required:
            self.setFixedWidth(required)

        for item in self._items.values():
            item.set_icon_size(self.icon_size)

        self._hide_tooltip_now()
        self.updateGeometry()
        return self

    def get_item(self, item_id: str) -> Optional[NavItem]:
        """按 ID 获取导航项"""
        return self._items.get(item_id)

    def _on_item_tooltip_requested(self, item):
        if (
            not self.isVisible()
            or not item.isEnabled()
            or not item.tooltip_text()
        ):
            return

        self._pending_tooltip_item = item
        if self._tooltip_owner is not item and self._tooltip.isVisible():
            self._tooltip.hide_now()
            self._tooltip_owner = None
        self._tooltip_timer.start()

    def _on_item_tooltip_hidden(self, item):
        if item is self._pending_tooltip_item:
            self._pending_tooltip_item = None
            self._tooltip_timer.stop()

        if self._tooltip_owner is item:
            self._tooltip.hide_animated()
            self._tooltip_owner = None
        elif self._tooltip.isVisible():
            self._tooltip.hide_animated()

    def _show_tooltip(self):
        item = self._pending_tooltip_item
        if item is None or not item.isVisible() or not item.isEnabled():
            return
        text = item.tooltip_text()
        if not text:
            return

        anchor = QRect(item.mapToGlobal(QPoint(0, 0)), item.size())
        self._tooltip_owner = item
        self._tooltip.show_for(text, anchor)

    def _hide_tooltip_now(self):
        if hasattr(self, "_tooltip_timer"):
            self._tooltip_timer.stop()
        self._pending_tooltip_item = None
        self._tooltip_owner = None
        if hasattr(self, "_tooltip"):
            self._tooltip.hide_now()

    def _on_theme_changed(self, theme_name):
        for item in self._items.values():
            item.update()
        if hasattr(self, "_tooltip"):
            self._tooltip.apply_theme()
            self._hide_tooltip_now()
        self.update()
