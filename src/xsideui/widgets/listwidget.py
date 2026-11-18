from ..utils.qt_compat import (
    Qt, QListWidget, QStyledItemDelegate,
    QWidget, QVBoxLayout, QPixmap, QImage, QIcon, QSize
)
from ..utils.border import XBorderOverlay, theme_radius
from ..utils.item_paint import paint_item, item_size_hint
from ..theme import theme_manager
from ..i18n import tr
from ..xenum import XColor
from ..icon import XIcon, IconName
from .label import XLabel
from .image import XImage
from ..utils.background import BackgroundMixin


class _XListWidgetItemDelegate(QStyledItemDelegate):
    """列表项委托：左右留白 + 项间分隔线（最后一项不绘制）。"""

    def paint(self, painter, option, index):
        paint_item(
            painter,
            option,
            index,
            separator=True,
            hover_bg=theme_manager.semantic_qcolor("fill.row_hover"),
            selected_bg=theme_manager.semantic_qcolor("fill.row_selected"),
            selected_hover_bg=theme_manager.semantic_qcolor("fill.row_selected"),
            text_color=theme_manager.semantic_qcolor("text.primary"),
            selected_text_color=theme_manager.semantic_qcolor("text.primary"),
            selection_bar=True,
            selection_bar_color=theme_manager.semantic_qcolor("icon.active"),
            single_height=44,
        )

    def sizeHint(self, option, index):
        return item_size_hint(index, single_height=44)


class XListWidget(QListWidget, BackgroundMixin):
    """列表组件"""

    def __init__(
            self,
            show_border=True,
            empty_text: str = tr("Empty Data"),
            parent=None,
            empty_subtext: str = "",
            empty_icon=IconName.EMOTION_HAPPY,
            empty_icon_size: int = 32,
            background=None
    ):
        """初始化列表控件。

            Args:
                show_border: 是否显示组件外边框。默认 True。
                    若嵌入其他容器（如 XCard 或 XCollapse）时，通常设为 False。
                empty_text: 空数据主提示文字。默认使用内置翻译文案。
                parent: 父级组件。
                empty_subtext: 空数据副提示文字，默认空字符串。
                empty_icon: 空状态图标，支持 IconName、图标名、路径、QIcon、QPixmap、QImage、bytes；传 None 隐藏图标。
                empty_icon_size: 空状态图标尺寸。
            """
        super().__init__(parent)
        self.setObjectName("XListWidget")
        self._show_border = show_border
        self._empty_text = empty_text
        self._empty_subtext = empty_subtext
        self._empty_icon_value = empty_icon
        self._empty_icon_size = max(1, int(empty_icon_size))
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._init_properties()
        self.setItemDelegate(_XListWidgetItemDelegate(self))
        self._empty_screen_handle = None
        self._init_empty_state()
        self.set_show_border(show_border)
        self._border_overlay = XBorderOverlay(
            self,
            radius=lambda: theme_radius("m"),
            color=lambda: theme_manager.color("border.default") if self._show_border else None,
        )
        self._init_background(background, self, "QListWidget#XListWidget")
        theme_manager.theme_changed.connect(self._refresh_empty_icon)

    def _init_properties(self):
        """初始化基本属性"""
        self.setFrameShape(QListWidget.NoFrame)
        self.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.setHorizontalScrollMode(QListWidget.ScrollPerPixel)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSelectionMode(QListWidget.SingleSelection)
        self.setFocusPolicy(Qt.NoFocus)

    def _empty_icon_source(self):
        icon = self._empty_icon_value
        size = self._empty_icon_size
        dpr = self.devicePixelRatioF()
        if isinstance(icon, (QPixmap, QImage, bytes)) or icon is None:
            return icon
        if isinstance(icon, QIcon):
            pix = icon.pixmap(int(size * dpr), int(size * dpr))
            if not pix.isNull():
                pix.setDevicePixelRatio(dpr)
            return pix
        if isinstance(icon, IconName):
            return XIcon.get(name=icon, size=size, color=XColor.TERTIARY).pixmap(target=self)
        if isinstance(icon, str):
            if (icon.startswith(":") or icon.startswith("data:image/")
                    or icon.endswith((".png", ".svg", ".jpg", ".jpeg", ".ico", ".bmp"))):
                return icon
            return XIcon.get(name=icon, size=size, color=XColor.TERTIARY).pixmap(target=self)
        return None

    def _init_empty_state(self):
        """初始化空状态提示"""
        self._empty_widget = QWidget(self.viewport())
        self._empty_widget.setObjectName("XListWidgetEmpty")
        self._empty_widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_widget.setGeometry(self.viewport().rect())
        self._empty_widget.setVisible(False)

        layout = QVBoxLayout(self._empty_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignCenter)

        self._empty_icon = XImage(
            source=self._empty_icon_source(),
            min_size=self._empty_icon_size,
        )
        self._empty_icon.setFixedSize(self._empty_icon_size, self._empty_icon_size)
        self._empty_icon.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        if self._empty_icon_value is None:
            self._empty_icon.hide()

        self._empty_title_label = XLabel(
            self._empty_text,
            style=XLabel.Style.H4,
            alignment=Qt.AlignCenter,
        )
        self._empty_title_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_label = self._empty_title_label

        self._empty_sub_label = XLabel(
            self._empty_subtext,
            style=XLabel.Style.CAPTION,
            alignment=Qt.AlignCenter,
        )
        self._empty_sub_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_sub_label.setVisible(bool(self._empty_subtext))

        layout.addStretch()
        layout.addWidget(self._empty_icon, 0, Qt.AlignCenter)
        layout.addWidget(self._empty_title_label, 0, Qt.AlignCenter)
        layout.addWidget(self._empty_sub_label, 0, Qt.AlignCenter)
        layout.addStretch()

        model = self.model()
        model.rowsInserted.connect(self._update_empty_state)
        model.rowsRemoved.connect(self._update_empty_state)
        model.modelReset.connect(self._update_empty_state)
        self._update_empty_state()

    def _refresh_empty_icon(self, *args):
        if not hasattr(self, "_empty_icon"):
            return
        if self._empty_icon_value is None:
            self._empty_icon.hide()
            return
        source = self._empty_icon_source()
        if source is not None:
            self._empty_icon.set_source(source)
            self._empty_icon.show()

    def _connect_empty_screen(self):
        handle = self.window().windowHandle() if self.window() is not None else None
        if handle is None or handle is self._empty_screen_handle:
            return
        if self._empty_screen_handle is not None:
            try:
                self._empty_screen_handle.screenChanged.disconnect(self._on_empty_screen_changed)
            except (RuntimeError, TypeError):
                pass
        handle.screenChanged.connect(self._on_empty_screen_changed)
        self._empty_screen_handle = handle

    def _on_empty_screen_changed(self, *args):
        self._refresh_empty_icon()

    def showEvent(self, event):
        super().showEvent(event)
        self._connect_empty_screen()
        self._refresh_empty_icon()

    def _update_empty_state(self, *args):
        """根据列表项数量自动显示/隐藏空状态"""
        self._empty_widget.setVisible(self.count() == 0)

    def resizeEvent(self, event):
        """同步空状态覆盖层尺寸"""
        super().resizeEvent(event)
        self._empty_widget.setGeometry(self.viewport().rect())

    def set_empty_text(self, text: str) -> 'XListWidget':
        """设置空数据主提示文字

        Args:
            text: 提示文字，支持 i18n 翻译键。

        Returns:
            self，支持链式调用
        """
        self._empty_text = text
        self._empty_label.setText(text)
        self._empty_label.setVisible(bool(text))
        return self

    def set_empty_subtext(self, text: str) -> 'XListWidget':
        """设置空数据副提示文字"""
        self._empty_subtext = text
        self._empty_sub_label.setText(text)
        self._empty_sub_label.setVisible(bool(text))
        return self

    def set_empty_texts(self, text: str, subtext: str = "") -> 'XListWidget':
        """同时设置两行空数据提示文字"""
        self.set_empty_text(text)
        self.set_empty_subtext(subtext)
        return self

    def empty_text(self) -> str:
        """获取空数据主提示文字"""
        return self._empty_text

    def empty_subtext(self) -> str:
        """获取空数据副提示文字"""
        return self._empty_subtext

    def set_empty_icon(self, icon, size: int = None) -> 'XListWidget':
        """设置空状态图标；传 None 隐藏图标"""
        self._empty_icon_value = icon
        if size is not None:
            self._empty_icon_size = max(1, int(size))
            self._empty_icon.setFixedSize(self._empty_icon_size, self._empty_icon_size)
        if icon is None:
            self._empty_icon.hide()
            return self
        self._empty_icon.show()
        self._empty_icon.set_source(self._empty_icon_source())
        return self

    def empty_icon(self):
        """获取空状态图标配置"""
        return self._empty_icon_value

    def set_show_border(self, show: bool) -> 'XListWidget':
        """
        动态设置是否显示边框

        Args:
            show: 是否显示边框

        Returns:
            self，支持链式调用
        """
        self._show_border = show
        # 使用 Qt 属性系统，以便 QSS 能够识别
        self.setProperty("hasBorder", str(show).lower())

        # 更新样式
        self.style().unpolish(self)
        self.style().polish(self)
        self.viewport().update()
        return self
