"""XListView Component — 基于 QListView 的列表视图组件。

支持富内容列表项、徽章、尾部图标、自定义行高和空状态。
"""
from typing import Union, Optional

from ..utils.qt_compat import (
    Qt, QListView, QAbstractItemView, QStyledItemDelegate, QWidget, QPalette, QColor,
    QVBoxLayout, QSize, QPixmap, QImage, QIcon, set_selection_rect_visible,
)
from ..utils.border import XBorderOverlay, theme_radius
from ..utils.item_paint import paint_item, item_size_hint
from ..utils.list_item import (
    XListItemRole, XListBadge, normalize_row_heights,
)
from ..theme import theme_manager
from ..i18n import tr
from ..xenum import XColor
from ..icon import XIcon, IconName
from .label import XLabel
from .image import XImage
from ..utils.background import BackgroundMixin


class _XListViewItemDelegate(QStyledItemDelegate):
    """列表视图富内容 delegate。"""

    def paint(self, painter, option, index):
        view = self.parent()
        alternate = bool(
            view is not None
            and view.alternatingRowColors()
            and index.row() % 2 == 1
        )
        paint_item(
            painter,
            option,
            index,
            separator=bool(getattr(view, "_separator_visible", False)),
            alternate_bg=theme_manager.semantic_qcolor("fill.row_alternate") if alternate else None,
            hover_bg=theme_manager.semantic_qcolor("fill.row_hover"),
            selected_bg=theme_manager.semantic_qcolor("fill.row_selected"),
            selected_hover_bg=theme_manager.semantic_qcolor("fill.row_selected"),
            text_color=theme_manager.semantic_qcolor("text.primary"),
            selected_text_color=theme_manager.semantic_qcolor("text.primary"),
            selection_bar=True,
            selection_bar_color=theme_manager.semantic_qcolor("icon.active"),
            row_heights=getattr(view, "_row_heights", None),
        )

    def sizeHint(self, option, index):
        view = self.parent()
        return item_size_hint(
            index,
            row_heights=getattr(view, "_row_heights", None),
        )


class XListView(QListView, BackgroundMixin):
    """支持富内容列表项的 QListView。"""

    def __init__(
            self,
            show_border: bool = True,
            selection_mode: QAbstractItemView.SelectionMode = QAbstractItemView.SingleSelection,
            drag_enabled: bool = False,
            show_alternating_colors: bool = False,
            parent=None,
            row_height=None,
            empty_text: str = None,
            empty_subtext: str = "",
            empty_icon=IconName.EMOTION_HAPPY,
            empty_icon_size: int = 32,
            separator_visible: bool = False,
            background=None,
    ):
        super().__init__(parent)
        # 斑马纹由 delegate 用 fill.row_alternate 绘制，屏蔽调色板自带底色
        palette = self.palette()
        palette.setColor(QPalette.AlternateBase, QColor(0, 0, 0, 0))
        self.setPalette(palette)
        self._show_border = show_border
        self._selection_mode = selection_mode
        self._drag_enabled = drag_enabled
        self._show_alternating_colors = show_alternating_colors
        self._separator_visible = bool(separator_visible)
        self._row_heights = normalize_row_heights(row_height)

        self._empty_text = empty_text if empty_text is not None else tr("Empty Data")
        self._empty_subtext = empty_subtext
        self._empty_icon_value = empty_icon
        self._empty_icon_size = max(1, int(empty_icon_size))
        self._empty_screen_handle = None

        self.setObjectName("XListView")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._init_properties()
        self._apply_properties()
        self.setItemDelegate(_XListViewItemDelegate(self))
        self._init_empty_state()
        self._border_overlay = XBorderOverlay(
            self,
            radius=lambda: theme_radius("m"),
            color=lambda: theme_manager.color("border.default") if self._show_border else None,
        )
        self._init_background(background, self, "QListView#XListView")
        self._update_empty_state()
        theme_manager.theme_changed.connect(self._refresh_empty_icon)

    def _init_properties(self):
        """初始化基本属性。"""
        self.setFrameShape(QListView.NoFrame)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSelectionMode(self._selection_mode)
        self.setFocusPolicy(Qt.NoFocus)
        self.setDragEnabled(self._drag_enabled)
        self.setAcceptDrops(self._drag_enabled)
        self.setDropIndicatorShown(self._drag_enabled)
        self.setDragDropMode(
            QAbstractItemView.DragOnly if self._drag_enabled else QAbstractItemView.NoDragDrop
        )
        self.setAlternatingRowColors(self._show_alternating_colors)
        self.setUniformItemSizes(False)
        set_selection_rect_visible(self, True)

    def _apply_properties(self):
        """应用属性样式。"""
        self.set_show_border(self._show_border)
        self.setProperty("alternatingColors", str(self._show_alternating_colors).lower())

    def _update_style(self):
        """刷新 QSS 样式。"""
        self.style().unpolish(self)
        self.style().polish(self)
        self.viewport().update()

    def _layout_changed(self, *args):
        """行高或内容布局变化。"""
        self.doItemsLayout()
        self.viewport().update()
        self.updateGeometry()

    # ==================== 富内容与尺寸 API ====================

    def set_separator_visible(self, visible: bool) -> 'XListView':
        """设置行间分隔线。"""
        self._separator_visible = bool(visible)
        self.viewport().update()
        return self

    def separator_visible(self) -> bool:
        """获取行间分隔线状态。"""
        return self._separator_visible

    def set_row_height(self, height: int) -> 'XListView':
        """设置所有行的固定行高。"""
        self._row_heights = normalize_row_heights(height)
        self._layout_changed()
        return self

    def set_row_heights(self, single: int = None, subtitle: int = None,
                        description: int = None) -> 'XListView':
        """按单行/双行/三行分别设置行高。"""
        values = dict(self._row_heights)
        for key, value in (
            ("single", single), ("subtitle", subtitle), ("description", description)
        ):
            if value is not None:
                values[key] = max(1, int(value))
        self._row_heights = values
        self._layout_changed()
        return self

    def row_height(self) -> int:
        """获取单行默认行高。"""
        return self._row_heights["single"]

    def row_heights(self) -> dict:
        """获取当前行高配置。"""
        return dict(self._row_heights)

    # ==================== 空状态 ====================

    def _empty_icon_source(self):
        icon = self._empty_icon_value
        size = self._empty_icon_size
        dpr = float(self.devicePixelRatioF() or 1.0)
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
        self._empty_widget = QWidget(self.viewport())
        self._empty_widget.setObjectName("XListViewEmpty")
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

    def _update_empty_state(self, *args):
        if not hasattr(self, "_empty_widget"):
            return
        model = self.model()
        empty = model is None or model.rowCount() == 0
        self._empty_widget.setGeometry(self.viewport().rect())
        if empty:
            self._empty_widget.raise_()
        self._empty_widget.setVisible(empty)

    def set_empty_text(self, text: str) -> 'XListView':
        """设置空状态主文字。"""
        self._empty_text = text
        self._empty_title_label.setText(text)
        self._empty_title_label.setVisible(bool(text))
        return self

    def set_empty_subtext(self, text: str) -> 'XListView':
        """设置空状态副文字。"""
        self._empty_subtext = text
        self._empty_sub_label.setText(text)
        self._empty_sub_label.setVisible(bool(text))
        return self

    def set_empty_texts(self, text: str, subtext: str = "") -> 'XListView':
        """同时设置空状态两行文字。"""
        self.set_empty_text(text)
        self.set_empty_subtext(subtext)
        return self

    def empty_text(self) -> str:
        return self._empty_text

    def empty_subtext(self) -> str:
        return self._empty_subtext

    def set_empty_icon(self, icon, size: int = None) -> 'XListView':
        """设置空状态图标；传 None 隐藏。"""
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
        return self._empty_icon_value

    def set_empty_icon_size(self, size: int) -> 'XListView':
        """设置空状态图标尺寸。"""
        self._empty_icon_size = max(1, int(size))
        self._empty_icon.setFixedSize(self._empty_icon_size, self._empty_icon_size)
        self._refresh_empty_icon()
        return self

    # ==================== 模型与布局 ====================

    def setModel(self, model):
        old_model = self.model()
        if old_model is not None:
            for signal, slot in (
                (old_model.rowsInserted, self._update_empty_state),
                (old_model.rowsRemoved, self._update_empty_state),
                (old_model.modelReset, self._update_empty_state),
                (old_model.modelReset, self._layout_changed),
                (old_model.layoutChanged, self._layout_changed),
                (old_model.dataChanged, self._on_data_changed),
            ):
                try:
                    signal.disconnect(slot)
                except (RuntimeError, TypeError):
                    pass

        super().setModel(model)
        if model is not None:
            model.rowsInserted.connect(self._update_empty_state)
            model.rowsRemoved.connect(self._update_empty_state)
            model.modelReset.connect(self._update_empty_state)
            model.modelReset.connect(self._layout_changed)
            model.layoutChanged.connect(self._layout_changed)
            model.dataChanged.connect(self._on_data_changed)
        self._update_empty_state()
        self._layout_changed()

    def _on_data_changed(self, top_left, bottom_right, roles=None):
        if roles is None or not roles or Qt.SizeHintRole in roles:
            self._layout_changed()
        else:
            self.viewport().update()

    # ==================== 现有 API ====================

    def set_show_border(self, show: bool) -> 'XListView':
        self._show_border = show
        self.setProperty("hasBorder", str(show).lower())
        self._update_style()
        return self

    def show_border(self) -> bool:
        return self._show_border

    def set_selection_mode(self, mode: QAbstractItemView.SelectionMode) -> 'XListView':
        self._selection_mode = mode
        self.setSelectionMode(mode)
        return self

    def selection_mode(self) -> QAbstractItemView.SelectionMode:
        return self._selection_mode

    def set_drag_enabled(self, enabled: bool) -> 'XListView':
        self._drag_enabled = enabled
        self.setDragEnabled(enabled)
        self.setAcceptDrops(enabled)
        self.setDropIndicatorShown(enabled)
        self.setDragDropMode(
            QAbstractItemView.DragOnly if enabled else QAbstractItemView.NoDragDrop
        )
        return self

    def is_drag_enabled(self) -> bool:
        return self._drag_enabled

    def set_alternating_row_colors(self, enabled: bool) -> 'XListView':
        self._show_alternating_colors = enabled
        self.setAlternatingRowColors(enabled)
        self.setProperty("alternatingColors", str(enabled).lower())
        self._update_style()
        return self

    def is_alternating_row_colors(self) -> bool:
        return self._show_alternating_colors

    def set_grid_size(self, width: int, height: Optional[int] = None) -> 'XListView':
        if height is None:
            height = width
        self.setGridSize(QSize(width, height))
        return self

    def set_icon_size(self, width: int, height: Optional[int] = None) -> 'XListView':
        if height is None:
            height = width
        self.setIconSize(QSize(width, height))
        return self

    def set_item_spacing(self, spacing: int) -> 'XListView':
        self.setSpacing(spacing)
        return self

    def set_view_mode(self, mode: str) -> 'XListView':
        if mode.lower() == "icon":
            self.setViewMode(QListView.IconMode)
        else:
            self.setViewMode(QListView.ListMode)
        return self

    def set_resize_mode(self, mode: str) -> 'XListView':
        if mode.lower() == "fixed":
            self.setResizeMode(QListView.Fixed)
        else:
            self.setResizeMode(QListView.Adjust)
        return self

    def set_word_wrap(self, wrap: bool) -> 'XListView':
        self.setWordWrap(wrap)
        return self

    def clear_selection(self) -> 'XListView':
        self.clearSelection()
        return self

    def select_all(self) -> 'XListView':
        self.selectAll()
        return self

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_empty_widget"):
            self._empty_widget.setGeometry(self.viewport().rect())

    def showEvent(self, event):
        super().showEvent(event)
        self._connect_empty_screen()
        self._refresh_empty_icon()
        self._update_empty_state()
