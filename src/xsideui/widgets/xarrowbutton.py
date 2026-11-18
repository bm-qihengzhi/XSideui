
from ..utils.qt_compat import QPushButton, QPainter, Qt, QRectF
from ..icon import XIcon
from ..theme import theme_manager


class XArrowButton(QPushButton):
    """自定义箭头按钮"""

    def __init__(self, icon_name, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self._hovered = False
        self._last_icon_size = 0
        self.setCursor(Qt.PointingHandCursor)
        self.setAutoRepeat(True)
        self.setAutoRepeatDelay(300)
        self.setAutoRepeatInterval(50)

    def enterEvent(self, event):
        self._hovered = True
        self.update()

    def leaveEvent(self, event):
        self._hovered = False
        self.update()

    def _get_color(self) -> str:
        if not self.isEnabled():
            return theme_manager.semantic_color("icon.disabled", theme_manager.color("text.disabled"))
        return theme_manager.semantic_color("icon.secondary", theme_manager.color("text.secondary"))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        background = None
        if self.isDown():
            background = theme_manager.semantic_qcolor("fill.pressed", theme_manager.color("fill.track"))
        elif self._hovered:
            background = theme_manager.semantic_qcolor("fill.hover", theme_manager.color("fill.track"))
        if background is not None:
            painter.setPen(Qt.NoPen)
            painter.setBrush(background)
            radius = min(4.0, self.width() / 2.0, self.height() / 2.0)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), radius, radius)

        color = self._get_color()

        # 如果按钮按下去(isDown)，增加 1px 偏移增加交互感
        offset = 1 if self.isDown() else 0
        rect = self.rect().adjusted(2, 2 + offset, -2, -2 + offset)

        # 显式按目标 DPR 取 pixmap，避免 QIcon.paint 选中更大画布后裁切右侧/底部。
        icon_size = max(1, min(rect.width(), rect.height()))
        self._last_icon_size = icon_size
        dpr = max(0.1, float(self.devicePixelRatioF() or 1.0))
        pixmap = XIcon.get(
            name=self.icon_name,
            color=color,
            size=icon_size,
        ).pixmap(dpr=dpr)
        if pixmap is not None and not pixmap.isNull():
            target = QRectF(
                rect.center().x() - icon_size / 2.0,
                rect.center().y() - icon_size / 2.0,
                icon_size,
                icon_size,
            )
            source = QRectF(0, 0, pixmap.width(), pixmap.height())
            painter.drawPixmap(target, pixmap, source)