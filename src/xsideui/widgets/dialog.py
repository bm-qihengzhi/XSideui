from ..utils.qt_compat import QWidget, QDialog, QVBoxLayout, QFrame, QGraphicsDropShadowEffect, QSizeGrip, QColor, \
    QIcon, Qt, QTimer, QEvent, QApplication, QCursor, QPainter, QSize, QRect, mouse_global_pos
from ..utils.border import XBorderOverlay, theme_radius
from ..icon import IconName, XIcon
from ..theme import theme_manager
from .title_bar import XTitleBar
from ..utils.background import BackgroundController


SHADOW_MARGIN = 18
GRIP_SIZE = 16


class _DialogSizeGrip(QSizeGrip):
    def paintEvent(self, event):
        pass


class XDialog(QDialog):
    """
    无边框Dialog窗口容器组件
    """

    SHADOW_MARGIN = SHADOW_MARGIN

    def __init__(self,
                 parent=None,
                 title: str = "XDialog",
                 logo: str = None,
                 show_close: bool = True,
                 background=None,
                 ):
        super().__init__(parent=parent)
        """初始化无边框对话框容器。

            Args:
                title: 对话框标题文字。
                logo: 标题栏图标路径、IconName 或 QIcon。若为 None 则不显示图标。
                show_close: 是否显示标题栏右侧的关闭按钮。
                parent: 父窗口。设置后对话框将以模态或非模态形式依附于父窗口。
            """
        self.setObjectName("xdialog")
        self._title = title
        self.setWindowTitle(title)
        self._logo = logo
        self._show_close = show_close

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self._drag_position = None
        self._is_dragging = False

        self._init_widget()
        self._bg_controller = BackgroundController(self, self.shadow_frame, "QFrame#shadow-frame")
        self._bg_controller.set(background)
        if logo is not None:
            self.set_logo(logo)

    def set_background(self, value):
        self._bg_controller.set(value)
        return self

    def background(self):
        return self._bg_controller.value()

    def _init_widget(self):
        """初始化窗口组件"""
        # 阴影缓冲区 (Margin)
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(
            SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN
        )
        self.root_layout.setSpacing(0)

        # 阴影容器 (Shadow Frame)
        self.shadow_frame = QFrame()
        self.shadow_frame.setObjectName("shadow-frame")
        self.root_layout.addWidget(self.shadow_frame)

        # 添加阴影效果（只创建一次，调整大小时通过 enabled 开关复用）
        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(12)
        self._shadow.setOffset(0, 4)
        shadow_color = QColor(theme_manager.color("shadow.color"))
        shadow_color.setAlpha(30)
        self._shadow.setColor(shadow_color)
        self.shadow_frame.setGraphicsEffect(self._shadow)
        self._shadow_restore_timer = QTimer(self)
        self._shadow_restore_timer.setSingleShot(True)
        self._shadow_restore_timer.timeout.connect(self._restore_shadow)
        self._border_overlay = XBorderOverlay(
            self.shadow_frame,
            radius=theme_radius("l"),
            color=lambda: theme_manager.color("border.default"),
        )

        # 内容区域 (业务组件放在这里)
        self.content_layout = QVBoxLayout(self.shadow_frame)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)

        # 标题栏
        self._setup_title_bar()
        self._setup_grips()

    def addWidget(self, widget: QWidget):
        """添加组件到内容区域

        Args:
            widget: 要添加的组件

        Returns:
            self (支持链式调用)
        """
        self.content_layout.addWidget(widget, 1)
        return self

    def addLayout(self, layout):
        """添加布局到内容区域

        Args:
            layout: 要添加的布局

        Returns:
            self (支持链式调用)
        """
        self.content_layout.addLayout(layout, 1)
        return self

    def resize_content(self, width: int, height: int) -> None:
        """按可见内容尺寸调整窗口（自动加上阴影边距）"""
        margin = self.SHADOW_MARGIN
        self.resize(int(width) + margin * 2, int(height) + margin * 2)

    def set_content_minimum_size(self, width: int, height: int) -> None:
        """按可见内容尺寸设置最小窗口尺寸（自动加上阴影边距）"""
        margin = self.SHADOW_MARGIN
        self.setMinimumSize(int(width) + margin * 2, int(height) + margin * 2)

    def content_size(self) -> QSize:
        """可见内容区尺寸（不含阴影边距）"""
        margin = self.SHADOW_MARGIN
        return QSize(max(0, self.width() - margin * 2),
                     max(0, self.height() - margin * 2))

    def content_rect(self) -> QRect:
        """可见内容区矩形（窗口本地坐标）"""
        margin = self.SHADOW_MARGIN
        return QRect(margin, margin,
                     max(0, self.width() - margin * 2),
                     max(0, self.height() - margin * 2))

    def content_global_rect(self) -> QRect:
        """可见内容区矩形（全局坐标，用于贴边/贴父窗口定位）"""
        return QRect(self.mapToGlobal(self.content_rect().topLeft()),
                     self.content_size())

    def set_title(self, title: str) -> 'XDialog':
        """设置窗口标题

        Args:
            title: 窗口标题

        Returns:
            self (支持链式调用)
        """
        self._title = title
        self.setWindowTitle(title)
        self.title_bar.set_title(title)
        return self

    def set_logo(self, icon) -> 'XDialog':
        """设置窗口图标

        Args:
            icon: 图标路径、IconName、图标名或 QIcon；传 None 清除图标

        Returns:
            self (支持链式调用)
        """
        window_icon = QIcon()
        if not (icon is None or (isinstance(icon, str) and not icon)):
            try:
                if isinstance(icon, QIcon):
                    window_icon = icon
                elif isinstance(icon, IconName):
                    window_icon = XIcon.get(name=icon, size=18).icon()
                elif isinstance(icon, str):
                    lower = icon.lower()
                    if icon.startswith(":") or lower.endswith(
                        (".png", ".svg", ".jpg", ".jpeg", ".ico", ".bmp")
                    ):
                        window_icon = QIcon(icon)
                    else:
                        window_icon = XIcon.get(name=icon, size=18).icon()
                else:
                    icon = None
            except Exception:
                window_icon = QIcon()
                icon = None

        self._logo = icon
        self.setWindowIcon(window_icon)
        self.title_bar.set_logo(icon)
        return self

    def hide_title_bar(self) -> 'XDialog':
        """隐藏标题栏

        Returns:
            self (支持链式调用)
        """
        self.title_bar.hide()
        return self

    def hide_minimize_button(self) -> 'XDialog':
        """隐藏最小化按钮

        Returns:
            self (支持链式调用)
        """
        if hasattr(self.title_bar, 'min_button'):
            self.title_bar.min_button.hide()
        return self

    def hide_maximize_button(self) -> 'XDialog':
        """隐藏最大化按钮

        Returns:
            self (支持链式调用)
        """
        if hasattr(self.title_bar, 'max_button'):
            self.title_bar.max_button.hide()
        return self

    def hide_theme_button(self) -> 'XDialog':
        """隐藏主题切换按钮

        Returns:
            self (支持链式调用)
        """
        if hasattr(self.title_bar, 'theme_btn'):
            self.title_bar.theme_btn.hide()
        return self

    def _setup_title_bar(self):
        """初始化标题栏"""
        self.title_bar = XTitleBar(
            title=self._title,
            logo=self._logo,
            show_min=False,
            show_max=False,
            show_close=self._show_close,
            show_dark=False,
            rounded_buttons=True,
            show_logo=not (
                self._logo is None
                or (isinstance(self._logo, str) and not self._logo)
            ),
            parent=self
        )

        self.title_bar.windowMinimumed.connect(self.showMinimized)
        self.title_bar.windowClosed.connect(self.close)
        self.content_layout.addWidget(self.title_bar, 0)

        self.title_bar.installEventFilter(self)

    def _setup_grips(self):
        """初始化窗口调整大小的抓手"""
        self.grips = []

        for _ in range(4):
            grip = _DialogSizeGrip(self)
            grip.setStyleSheet("background-color: transparent; border: none;")
            grip.setFixedSize(GRIP_SIZE, GRIP_SIZE)
            self.grips.append(grip)

        self._update_grips_position()

    def _update_grips_position(self):
        """更新抓手位置"""
        self.grips[0].move(self.width() - GRIP_SIZE, self.height() - GRIP_SIZE)
        self.grips[1].move(0, self.height() - GRIP_SIZE)
        self.grips[2].move(0, 0)
        self.grips[3].move(self.width() - GRIP_SIZE, 0)

    def showEvent(self, event):
        super().showEvent(event)
        geo = self.frameGeometry()
        p = self.parent()
        if p:
            parent_center = p.mapToGlobal(p.rect().center())
            screen = QApplication.screenAt(parent_center)
        else:
            screen = QApplication.screenAt(QCursor.pos())
            parent_center = None

        screen = screen or QApplication.primaryScreen()
        if not screen:
            return

        avail = screen.availableGeometry()
        if parent_center is None:
            parent_center = avail.center()
        geo.moveCenter(parent_center)
        x = max(avail.left(), min(geo.left(), avail.right() - geo.width() + 1))
        y = max(avail.top(), min(geo.top(), avail.bottom() - geo.height() + 1))
        self.move(x, y)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        grip_color = QColor(theme_manager.color("shadow.color"))
        grip_color.setAlpha(1)
        for grip in getattr(self, "grips", []):
            painter.fillRect(grip.geometry(), grip_color)

    def resizeEvent(self, event):
        # 在调整大小开始时，暂时禁用阴影效果，减少 CPU 负担
        if self._shadow.isEnabled():
            self._shadow.setEnabled(False)
        super().resizeEvent(event)
        self._shadow_restore_timer.start(100)

        self._update_grips_position()

    def _restore_shadow(self):
        # 重新启用阴影效果
        if not self._shadow.isEnabled():
            self._shadow.setEnabled(True)

    def eventFilter(self, obj, event):
        """事件过滤器，处理标题栏的鼠标事件
        
        Args:
            obj: 事件对象
            event: 事件类型
            
        Returns:
            bool: 是否处理了事件
        """
        if obj == self.title_bar:
            if event.type() == QEvent.MouseButtonPress:
                if event.button() == Qt.LeftButton:
                    self._is_dragging = True
                    self._drag_position = mouse_global_pos(event) - self.frameGeometry().topLeft()
                    event.accept()
                    return True
            elif event.type() == QEvent.MouseMove:
                if self._is_dragging and event.buttons() == Qt.LeftButton:
                    self.move(mouse_global_pos(event) - self._drag_position)
                    event.accept()
                    return True
            elif event.type() == QEvent.MouseButtonRelease:
                if event.button() == Qt.LeftButton:
                    self._is_dragging = False
                    event.accept()
                    return True
        return super().eventFilter(obj, event)
