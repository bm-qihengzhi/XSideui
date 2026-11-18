from typing import Callable, Optional, Union
from ..utils.qt_compat import (QMenu, QAction, QWidget, QApplication, QIcon, QCursor, Qt, QPoint, QEvent,
                               exec_menu)
from ..utils.border import XBorderOverlay, theme_radius
from ..theme import theme_manager
from ..i18n import XI18N
from ..icon import XIcon
from ..utils.background import BackgroundMixin


def _coerce_qicon(icon):
    if isinstance(icon, QIcon):
        return icon
    if isinstance(icon, str):
        return QIcon(icon)
    icon_method = getattr(icon, "icon", None)
    if callable(icon_method):
        qicon = icon_method()
        if isinstance(qicon, QIcon):
            return qicon
    raise TypeError("icon must be an XIcon, QIcon, or icon path string")


class XMenu(QMenu, BackgroundMixin):
    """菜单组件"""

    def __init__(self, title: str = "", parent=None, background=None):
        """初始化菜单组件。

            Args:
                title: 菜单标题文本。
                parent: 父级组件。
            """
        super().__init__(title, parent)
        self.setWindowFlags(
            Qt.Popup |
            Qt.FramelessWindowHint |
            Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setObjectName("xmenu")

        self.setMouseTracking(True)
        self.setContentsMargins(0, 0, 0, 0)

        self._action_keys = []  # 存储菜单项的翻译键
        self._border_overlay = XBorderOverlay(
            self,
            radius=theme_radius("m"),
            color=lambda: theme_manager.color("border.default"),
        )
        self._init_background(background, self, "QMenu#xmenu")


    def add_action(
            self,
            text: str,
            icon: Optional[Union[XIcon, QIcon, str]] = None,
            triggered: Optional[Callable] = None,
            shortcut: Optional[str] = None,
    ) -> QAction:
        """
        便捷添加菜单项

        Args:
            text: 菜单项文本或翻译键
            icon: 菜单项图标，支持 XIcon、QIcon 或图标路径字符串。
                传入 XIcon 时会跟随主题切换自动更新颜色。
            triggered: 菜单项点击回调函数
            shortcut: 快捷键字符串，如 "Ctrl+S"

        Returns:
            QAction: 创建的菜单项对象
        """
        self._action_keys.append(text)
        translated = XI18N.x_tr(text)

        if icon is not None:
            action = QAction(_coerce_qicon(icon), translated, self)
        else:
            action = QAction(translated, self)

        if shortcut:
            action.setShortcut(shortcut)
        if triggered:
            action.triggered.connect(triggered)

        self.addAction(action)
        return action

    def add_submenu(self, title: str, icon: Optional[Union[XIcon, QIcon, str]] = None) -> 'XMenu':
        """
        便捷添加子菜单

        确保子菜单也继承 XMenu 的圆角和无边框特性

        Args:
            title: 子菜单标题
            icon: 子菜单图标，支持 XIcon、QIcon 或图标路径字符串。
                传入 XIcon 时会跟随主题切换自动更新颜色。

        Returns:
            XMenu: 创建的子菜单对象
        """
        self._action_keys.append(title)
        translated = XI18N.x_tr(title)

        submenu = XMenu(translated, self)
        if icon is not None:
            submenu.setIcon(_coerce_qicon(icon))
        self.addMenu(submenu)

        return submenu

    def exec_at_widget(self, widget: QWidget, offset=QPoint(0, 4)):
        """
        在指定控件的下方对齐弹出菜单，并进行屏幕边界检查
        
        Args:
            widget: 目标控件，菜单将显示在该控件下方
            offset: 偏移量，默认向下偏移 4 像素
            
        Returns:
            QAction: 被触发的菜单项，如果没有则返回 None
        """
        if not widget:
            return exec_menu(self, QCursor.pos())

        gp = widget.mapToGlobal(QPoint(0, widget.height()))
        target_pos = gp + offset

        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen:
            available_geo = screen.availableGeometry()
            if target_pos.y() + self.sizeHint().height() > available_geo.bottom():
                target_pos.setY(gp.y() - widget.height() - self.sizeHint().height() - offset.y())

        return exec_menu(self, target_pos)

    def showEvent(self, event):
        """
        显示事件处理

        显示时确保菜单有最小宽度，避免菜单过窄

        Args:
            event: 显示事件对象
        """
        # Qt 6.7+ 的 windows11 style 会给菜单 popup 自动挂 QGraphicsDropShadowEffect
        # （blur 3 / offset 3,3），NoDropShadowWindowHint 不会移除它，
        # 在透明圆角窗口上渲染出右下角黑色直角色块（QTBUG-134257），
        # XMenu 自绘边框、禁用系统阴影，这里统一清掉
        if self.graphicsEffect() is not None:
            self.setGraphicsEffect(None)
        self.setMinimumWidth(max(self.width(), 160))
        super().showEvent(event)

    def changeEvent(self, event):
        """显式捕获国际化事件"""
        if event.type() == QEvent.LanguageChange:
            # 强制触发刷新
            self.retranslateUi()
        super().changeEvent(event)

    def clear(self):
        super().clear()
        self._action_keys.clear()

    def retranslateUi(self):
        """当语言切换或文本更新时调用"""
        if not self._action_keys:
            return
        actions = self.actions()
        for i, text_key in enumerate(self._action_keys):
            if text_key and i < len(actions):
                translated = XI18N.x_tr(text_key)
                actions[i].setText(translated)


