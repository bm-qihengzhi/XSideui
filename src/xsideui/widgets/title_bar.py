from typing import Union

from ..utils.qt_compat import QFrame, QHBoxLayout, QLabel, QSizePolicy, QIcon, Signal, QPoint, Qt, QPushButton, QPainter, QColor, QRect, QSize, QT_VERSION

from ..icon import IconName, XIcon
from ..theme import theme_manager
from ..xenum import XColor
from .label import XLabel


_HOVER_MARGIN = 4


def _resolve_hover_radius() -> int:
    """从主题解析按钮 hover 背景圆角（radius_s），失败回退 4px"""
    try:
        return int(str(theme_manager.border_radius.get("s", "4px")).replace("px", "").strip())
    except (ValueError, TypeError):
        return 4


class _TitleBarButton(QPushButton):
    def __init__(self, icon_name, is_close=False, parent=None, rounded=False):
        super().__init__(parent)
        self._icon_name = icon_name
        self._is_close = is_close
        self._rounded = rounded
        self._hover_radius = _resolve_hover_radius() if rounded else 0
        self._native_hover = False
        self.setFixedSize(36, 36)
        # 标题栏图标按钮不能成为 QDialog 的默认按钮：
        # 否则窗口里按回车会触发它（默认是关闭按钮 -> 回车直接关窗）
        self.setAutoDefault(False)
        self.setFocusPolicy(Qt.NoFocus)
        self.setIconSize(QSize(16, 16))
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)

    def setButtonIcon(self, icon_name):
        self._icon_name = icon_name
        self.update()

    def set_native_hover(self, hovered: bool):
        hovered = bool(hovered)
        if self._native_hover == hovered:
            return
        self._native_hover = hovered
        self.update()

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def _icon_color(self) -> str:
        if not self.isEnabled():
            return theme_manager.semantic_color("icon.disabled")
        hovered = self.underMouse() or self._native_hover
        if self._is_close and (hovered or self.isDown()):
            return theme_manager.semantic_color("text.inverse")
        return theme_manager.semantic_color("icon.secondary")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        rect = self.rect()

        hovered = self.underMouse() or self._native_hover
        bg = None
        if self._is_close:
            if self.isDown():
                bg = QColor(theme_manager.color("danger")).lighter(110)
            elif hovered:
                bg = QColor(theme_manager.color("danger"))
        else:
            if self.isDown() or hovered:
                bg = theme_manager.semantic_qcolor("text.primary")
                bg.setAlphaF(0.08 if self.isDown() else 0.04)

        if bg is not None:
            if self._rounded:
                p.setRenderHint(QPainter.Antialiasing, True)
                p.setPen(Qt.NoPen)
                p.setBrush(bg)
                m = _HOVER_MARGIN
                radius = _resolve_hover_radius()
                p.drawRoundedRect(
                    rect.adjusted(m, m, -m, -m),
                    radius,
                    radius,
                )
                p.setRenderHint(QPainter.Antialiasing, False)
            else:
                p.fillRect(rect, bg)

        color = self._icon_color()
        icon = XIcon.get(name=self._icon_name, size=16, color=color).icon()
        if icon:
            icon_size = self.iconSize()
            x = (rect.width() - icon_size.width()) // 2
            y = (rect.height() - icon_size.height()) // 2
            icon.paint(p, QRect(x, y, icon_size.width(), icon_size.height()))


class XTitleBar(QFrame):
    """标题栏组件"""

    windowMinimumed = Signal()
    windowMaximumed = Signal()
    windowsMaxOrNor = Signal()
    windowNormaled = Signal()
    windowClosed = Signal()
    windowMoved = Signal(QPoint)

    def __init__(
        self,
        title: str = "XSideUI",
        logo: str = '',
        show_min: bool = True,
        show_max: bool = True,
        show_close: bool = True,
        show_dark: bool = True,
        rounded_buttons: bool = False,
        parent=None,
        show_logo: bool = True
    ):
        """初始化标题栏

        Args:
            title: 窗口标题
            logo: 窗口图标路径
            show_min: 是否显示最小化按钮
            show_max: 是否显示最大化按钮
            show_dark: 是否显示明暗主题切换按钮
            show_close: 是否显示关闭按钮
            rounded_buttons: 窗口控制按钮 hover 背景是否使用内缩圆角
            parent: 父组件
            show_logo: 是否显示标题栏图标
        """
        super().__init__(parent)
        self.setObjectName("xtitlebar")
        self._title = title
        self._show_logo = show_logo
        if show_logo:
            self._logo = logo or IconName.XSIDEUI
        else:
            self._logo = None
        self._show_min = show_min
        self._show_max = show_max
        self._show_dark = show_dark
        self._show_close = show_close
        self._rounded_buttons = rounded_buttons
        self._connected_handle = None
        self.setMinimumHeight(36)
        
        theme_manager.initialize()
        self._init_ui()
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _init_ui(self):
        """初始化用户界面"""
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # 左侧：图标 + 标题
        self.left_layout = QHBoxLayout()
        self.left_layout.setContentsMargins(10, 0, 0, 0)
        self.left_layout.setSpacing(8)

        if self._logo:
            self.icon_label = QLabel()
            self.icon_label.setObjectName("xtitlebarlogo")
            self.icon_label.setFixedSize(18, 18)
            self.icon_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.left_layout.addWidget(self.icon_label)

            self.set_logo(self._logo)

        self.title_label = XLabel(self._title, selectable=False)
        self.title_label.setObjectName("xtitlebartitle")
        self.title_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.left_layout.addWidget(self.title_label)

        # 中间区：用来接收用户 add_widget 的组件
        self.middle_layout = QHBoxLayout()
        self.middle_layout.addStretch(1)

        # 右侧：按钮组
        self.right_layout = QHBoxLayout()
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.setSpacing(0)

        self._setup_window_buttons()

        self.main_layout.addLayout(self.left_layout)
        self.main_layout.addLayout(self.middle_layout, 1)
        self.main_layout.addLayout(self.right_layout)

    def add_widget(self, widget):
        """标题栏添加自定义组件"""
        widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        widget.setProperty("titleBarInteractive", True)

        if self.middle_layout.count() == 0:
            self.middle_layout.addStretch(1)
        self.middle_layout.addWidget(widget)

    def _setup_window_buttons(self):
        if self._show_dark:
            icon_name = IconName.MOON if theme_manager.is_dark else IconName.SUN
            self.theme_btn = _TitleBarButton(icon_name, parent=self, rounded=self._rounded_buttons)
            self.theme_btn.clicked.connect(self._toggle_theme)
            self.right_layout.addWidget(self.theme_btn)

        if self._show_min:
            self.min_button = _TitleBarButton(IconName.MINUS, parent=self, rounded=self._rounded_buttons)
            self.min_button.clicked.connect(self.windowMinimumed.emit)
            self.right_layout.addWidget(self.min_button)

        if self._show_max:
            self.max_button = _TitleBarButton(IconName.FULL_SCREEN, parent=self, rounded=self._rounded_buttons)
            self.max_button.clicked.connect(self._toggle_maximize)
            self.right_layout.addWidget(self.max_button)

        if self._show_close:
            self.close_button = _TitleBarButton(IconName.CLOSE, is_close=True, parent=self, rounded=self._rounded_buttons)
            self.close_button.clicked.connect(self.windowClosed.emit)
            self.right_layout.addWidget(self.close_button)

    def _toggle_theme(self):
        theme_manager.toggle_theme()
        if theme_manager.is_dark:
            self.theme_btn.setButtonIcon(IconName.MOON)
        else:
            self.theme_btn.setButtonIcon(IconName.SUN)

    def _toggle_maximize(self):
        """切换最大化状态"""
        self.windowsMaxOrNor.emit()


    def _logo_pixmap(self, icon):
        dpr = self.devicePixelRatioF()
        logical_size = 18
        physical = max(1, int(logical_size * dpr + 0.5))
        if isinstance(icon, IconName) or (
            isinstance(icon, str)
            and not icon.startswith(":")
            and not icon.endswith((".png", ".svg", ".jpg", ".jpeg", ".ico", ".bmp"))
        ):
            return XIcon.get(name=icon, size=logical_size, color=XColor.PRIMARY).pixmap(dpr=dpr)

        if isinstance(icon, QIcon):
            qicon = icon
        elif isinstance(icon, str):
            qicon = QIcon(icon)
        else:
            return None

        if QT_VERSION == 6:
            pix = qicon.pixmap(QSize(logical_size, logical_size), dpr)
        else:
            pix = qicon.pixmap(physical, physical)
        if pix.isNull():
            return None
        if pix.width() > physical or pix.height() > physical:
            pix = pix.scaled(physical, physical,
                             Qt.KeepAspectRatio, Qt.SmoothTransformation)
        # 用实际像素反推 DPR：125% 下 int(18*1.25+0.5)=23，若按 dpr 设置，
        # 逻辑尺寸会变成 18.4，超出 18px 的 QLabel 而裁掉右侧圆角。
        pix.setDevicePixelRatio(max(1.0, pix.width() / float(logical_size)))
        return pix

    def set_logo(self, icon: Union[str, IconName, QIcon]):
        """设置图标"""
        if icon is None or (isinstance(icon, str) and not icon):
            self._logo = None
            if hasattr(self, "icon_label"):
                self.icon_label.clear()
                self.icon_label.hide()
            return

        if not hasattr(self, "icon_label"):
            self.icon_label = QLabel()
            self.icon_label.setObjectName("xtitlebarlogo")
            self.icon_label.setFixedSize(18, 18)
            self.icon_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.left_layout.insertWidget(0, self.icon_label)

        try:
            pix = self._logo_pixmap(icon)
            if pix is None or pix.isNull():
                return
            self.icon_label.setPixmap(pix)
            if self.isVisible():
                self.icon_label.show()
            self._logo = icon
        except Exception as e:
            print(f"Failed to set logo: {e}")

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, "icon_label"):
            self.icon_label.setVisible(bool(self._logo))
        # 窗口句柄可能变化，按句柄比对重连，避免跨屏后 DPR 变化收不到通知
        handle = self.window().windowHandle()
        if handle is not self._connected_handle:
            if self._connected_handle is not None:
                try:
                    self._connected_handle.screenChanged.disconnect(self._on_screen_changed)
                except (RuntimeError, TypeError):
                    pass
            if handle is not None:
                handle.screenChanged.connect(self._on_screen_changed)
            self._connected_handle = handle

    def _on_screen_changed(self, *args):
        if self._logo:
            self.set_logo(self._logo)

    def _on_theme_changed(self, *args):
        if self._logo:
            self.set_logo(self._logo)
        self._sync_theme_button()

    def _sync_theme_button(self):
        button = getattr(self, "theme_btn", None)
        if button is not None:
            button.setButtonIcon(IconName.MOON if theme_manager.is_dark else IconName.SUN)

    def set_title(self, title: str):
        """设置标题"""
        self._title = title
        self.title_label.setText(title)




