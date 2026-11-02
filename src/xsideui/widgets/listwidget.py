from ..utils.qt_compat import (
    Qt, QListWidget, QStyledItemDelegate,
    QWidget, QVBoxLayout
)
from ..utils.border import XBorderOverlay, theme_radius, alpha_color
from ..utils.item_paint import paint_item
from ..theme import theme_manager
from ..i18n import tr
from ..xenum import XColor
from ..icon import XIcon, IconName
from .label import XLabel
from .image import XImage


class _XListWidgetItemDelegate(QStyledItemDelegate):
    """列表项委托：左右留白 + 项间分隔线（最后一项不绘制）。"""

    def paint(self, painter, option, index):
        paint_item(
            painter,
            option,
            index,
            separator=True,
            hover_bg=alpha_color(theme_manager.colors.fill, 0.1),
            selected_bg=alpha_color(theme_manager.colors.primary, 0.1),
            selected_hover_bg=alpha_color(theme_manager.colors.primary, 0.1),
            text_color=theme_manager.colors.text_1,
            selected_text_color=theme_manager.colors.text_1,
        )


class XListWidget(QListWidget):
    """列表组件"""

    def __init__(
            self,
            show_border=True,
            empty_text: str = tr("Empty Data"),
            parent=None
    ):
        """初始化列表控件。

            Args:
                show_border: 是否显示组件外边框。默认 True。
                    若嵌入其他容器（如 XCard 或 XCollapse）时，通常设为 False。
                empty_text: 空数据提示文字。默认使用内置翻译文案。
                parent: 父级组件。
            """
        super().__init__(parent)
        self.setObjectName("XListWidget")
        self._show_border = show_border
        self._empty_text = empty_text
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._init_properties()
        self.setItemDelegate(_XListWidgetItemDelegate(self))
        self._init_empty_state()
        self.set_show_border(show_border)
        self._border_overlay = XBorderOverlay(
            self,
            radius=lambda: theme_radius("m"),
            color=lambda: theme_manager.colors.border if self._show_border else None,
        )

    def _init_properties(self):
        """初始化基本属性"""
        self.setFrameShape(QListWidget.NoFrame)
        self.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.setHorizontalScrollMode(QListWidget.ScrollPerPixel)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSelectionMode(QListWidget.SingleSelection)
        self.setFocusPolicy(Qt.NoFocus)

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
            source=XIcon.get(name=IconName.EMOTION_HAPPY, color=XColor.TERTIARY, size=32).pixmap(),
            min_size=32,
        )
        self._empty_icon.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self._empty_label = XLabel(
            self._empty_text,
            style=XLabel.Style.SECONDARY,
            alignment=Qt.AlignCenter,
        )
        self._empty_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        layout.addStretch()
        layout.addWidget(self._empty_icon)
        layout.addWidget(self._empty_label)
        layout.addStretch()

        model = self.model()
        model.rowsInserted.connect(self._update_empty_state)
        model.rowsRemoved.connect(self._update_empty_state)
        model.modelReset.connect(self._update_empty_state)
        self._update_empty_state()

    def _update_empty_state(self, *args):
        """根据列表项数量自动显示/隐藏空状态"""
        self._empty_widget.setVisible(self.count() == 0)

    def resizeEvent(self, event):
        """同步空状态覆盖层尺寸"""
        super().resizeEvent(event)
        self._empty_widget.setGeometry(self.viewport().rect())

    def set_empty_text(self, text: str) -> 'XListWidget':
        """设置空数据提示文字

        Args:
            text: 提示文字，支持 i18n 翻译键。

        Returns:
            self，支持链式调用
        """
        self._empty_text = text
        self._empty_label.setText(text)
        return self

    def empty_text(self) -> str:
        """获取空数据提示文字

        Returns:
            当前设置的原始提示文字
        """
        return self._empty_text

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
