from enum import Enum
from typing import Union

from ..utils.qt_compat import (Qt, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
                               QWidget, QVBoxLayout, QEvent, QPainter, QRect, QRectF, QCursor, QModelIndex,
                               QStyledItemDelegate, QStyle, QPalette, QColor, mouse_pos)
from .label import XLabel
from ..i18n import XI18N, tr
from .image import XImage
from ..icon import XIcon, IconName
from ..xenum import XColor
from ..theme import theme_manager
from ..utils.background import BackgroundMixin
from ..utils.border import draw_hairline


class _XTableItemDelegate(QStyledItemDelegate):
    """表格项绘制。

    行模式与单元格模式的背景都在这里画一次：行模式把整行铺满后再让
    单元格绘制内容，避免逐格拼接产生竖缝；单元格模式只填当前格。
    """

    def paint(self, painter, option, index):
        table = self.parent()
        if table is not None:
            table._paint_item_background(painter, option, index)
        super().paint(painter, option, index)


class _XTableHeader(QHeaderView):
    """表头：底部 1 物理像素分割线由 painter 绘制。

    QSS 的 1px 边框在 125% / 150% 下会摊成 2 个物理像素的软边，
    这里统一改成设备像素对齐的绘制。
    """

    def paintSection(self, painter, rect, logicalIndex):
        super().paintSection(painter, rect, logicalIndex)
        if self.height() <= 0:
            return
        # 每个可见 section 都补一段底部线，拼出整条表头分割线。
        # QSS section 绘制会留下裁剪状态，这里显式关闭裁剪后再画。
        painter.save()
        painter.setClipping(False)
        draw_hairline(
            painter,
            0,
            self.width(),
            self.height() - 1,
            theme_manager.color("border.default"),
        )
        painter.restore()


class XTableWidget(QTableWidget, BackgroundMixin):
    """格组件"""

    class Style(Enum):
        """表格样式枚举"""
        DEFAULT = "default"
        STRIPED = "striped"

    def __init__(
            self,
            headers: list = None,
            column_widths: list = None,
            alignment: Qt.Alignment = Qt.AlignLeft | Qt.AlignVCenter,
            style: Union[Style, str] = Style.DEFAULT,
            row_height: int = 48,
            parent=None,
            row_hover: bool = False,
            select_mode: str = "row",
            hover_mode: str = None,
            background=None
    ):
        """初始化表格组件。

            Args:
                headers: 表头标题列表。
                column_widths: 各列的宽度。使用像素值，若设为 -1 则该列开启自动拉伸。
                alignment: 单元格内容的对齐方式。
                style: 表格风格。'default' 为纯色背景，'striped' 为交替行颜色。
                row_height: 统一的行高设置。
                parent: 父级组件。
                row_hover: 兼容参数，等价于 hover_mode="row"。
                select_mode: 选中粒度，"row" 整行（默认）或 "cell" 单元格。
                hover_mode: 悬停粒度，"row" / "cell" / "none"；
                    传 None 时由 row_hover 推导（row_hover=True -> "row"）。
            """
        super().__init__(parent)
        self.setHorizontalHeader(_XTableHeader(Qt.Horizontal, self))
        # 选中底色由本组件绘制：屏蔽 Qt 原生高亮，否则高版本 Qt 会盖上一层系统蓝
        palette = self.palette()
        palette.setColor(QPalette.Highlight, QColor(0, 0, 0, 0))
        palette.setColor(QPalette.HighlightedText, palette.color(QPalette.Text))
        self.setPalette(palette)
        self._i18n_header_keys = headers
        self.default_alignment = alignment
        self._select_mode = "cell" if str(select_mode).lower() == "cell" else "row"
        if hover_mode is None:
            hover_mode = "row" if row_hover else "none"
        hover_mode = str(hover_mode).lower()
        self._hover_mode = hover_mode if hover_mode in ("row", "cell", "none") else "none"
        self._row_hover = self._hover_mode == "row"
        self._hover_row = -1
        self._hover_col = -1
        self.setItemDelegate(_XTableItemDelegate(self))
        self._init_ui(style, row_height)
        self._init_background(
            background,
            self,
            "QTableWidget#xtablewidget-default, QTableWidget#xtablewidget-striped",
        )
        if headers:
            self.setColumnCount(len(headers))
        self._empty_screen_handle = None
        self._init_empty_state()
        self._init_state_tracking()
        self.retranslateUi()
        if column_widths:
            self._init_column_widths(column_widths)
        self.set_alignment(alignment)
        self._update_empty_state()

    def _init_state_tracking(self):
        """选中 / 悬停只维护状态，具体绘制交给 delegate 和 paintEvent。"""
        self.itemSelectionChanged.connect(self._on_selection_changed)
        theme_manager.theme_changed.connect(self._refresh_empty_icon)
        theme_manager.theme_changed.connect(self.viewport().update)
        model = self.model()
        model.rowsInserted.connect(self._on_selection_changed)
        model.rowsRemoved.connect(self._on_selection_changed)
        model.modelReset.connect(self._on_selection_changed)
        if self._hover_mode != "none":
            self.viewport().installEventFilter(self)
            self.verticalScrollBar().valueChanged.connect(self._refresh_hover_from_cursor)
            self.horizontalScrollBar().valueChanged.connect(self._refresh_hover_from_cursor)
            self.horizontalHeader().sectionResized.connect(self._refresh_hover_from_cursor)

    def _on_selection_changed(self, *args):
        self.viewport().update()

    def _visible_row_rect(self, row: int) -> QRect:
        """行在视口中的可见矩形（整行宽）。"""
        if row < 0 or row >= self.rowCount():
            return QRect()
        viewport_rect = self.viewport().rect()
        top = self.rowViewportPosition(row)
        bottom = top + self.rowHeight(row) - 1
        y1 = max(viewport_rect.top(), top)
        y2 = min(viewport_rect.bottom(), bottom)
        if y2 < y1:
            return QRect()
        return QRect(viewport_rect.left(), y1, viewport_rect.width(), y2 - y1 + 1)

    def _row_fill_color(self, row: int, selected: bool):
        if selected:
            return theme_manager.semantic_qcolor("fill.row_selected")
        if self._hover_mode == "row" and row == self._hover_row:
            return theme_manager.semantic_qcolor("fill.row_hover")
        if self.objectName() == "xtablewidget-striped" and row % 2 == 1:
            return theme_manager.semantic_qcolor("fill.row_alternate")
        return None

    def _paint_item_background(self, painter, option, index):
        """delegate 回调：按当前模式绘制整行或单元格背景。"""
        row, column = index.row(), index.column()
        selected = bool(option.state & QStyle.State_Selected)

        if self._select_mode == "row":
            # 行模式必须在这里设置 backgroundBrush 交给 QStyle 填充：
            # 如果在 paintEvent 里先画，随后的单元格绘制会把底色盖掉，
            # 结果只有列右侧的空白区域能看到整行色，看起来像"只有单元格 hover"
            color = self._row_fill_color(row, selected)
            if color is not None:
                # 先铺底色，再清掉选中/悬停状态交给 QStyle 绘制文字：
                # 否则样式会在底色之上再叠一层半透明高亮，并在列边界补 1px 边框
                painter.fillRect(option.rect, color)
                option.state = option.state & ~QStyle.State_Selected
                option.state = option.state & ~QStyle.State_MouseOver
            return

        if selected:
            # 单元格选中不叠 hover，避免同一格出现两种底色
            color = theme_manager.semantic_qcolor("fill.row_selected")
        elif (
            self._hover_mode == "cell"
            and row == self._hover_row
            and column == self._hover_col
        ):
            color = theme_manager.semantic_qcolor("fill.row_hover")
        elif self.objectName() == "xtablewidget-striped" and row % 2 == 1:
            color = theme_manager.semantic_qcolor("fill.row_alternate")
        else:
            color = None
        if color is not None:
            painter.fillRect(option.rect, color)

    def _set_hover_row(self, row: int, force: bool = False):
        if self._hover_mode != "row":
            return
        if row < 0 or row >= self.rowCount():
            row = -1
        if row == self._hover_row and not force:
            return
        self._hover_row = row
        self.viewport().update()

    def _set_hover_cell(self, row: int, column: int, force: bool = False):
        if self._hover_mode not in ("row", "cell"):
            return
        if row < 0 or row >= self.rowCount() or column < 0 or column >= self.columnCount():
            row, column = -1, -1
        if self._hover_mode == "row":
            column = -1
        if not force and row == self._hover_row and column == self._hover_col:
            return
        previous = self._hover_row
        self._hover_row = row
        self._hover_col = column
        # 只刷新受影响的行，避免整表重绘造成的观感抖动
        for target in (previous, row):
            if target < 0:
                continue
            rect = self._visible_row_rect(target)
            if not rect.isEmpty():
                self.viewport().update(rect)

    def _refresh_hover_from_cursor(self, *args):
        if self._hover_mode == "none":
            return
        pos = self.viewport().mapFromGlobal(QCursor.pos())
        if not self.viewport().rect().contains(pos):
            self._set_hover_cell(-1, -1, force=True)
            return
        index = self.indexAt(pos)
        if index.isValid():
            self._set_hover_cell(index.row(), index.column(), force=True)
        else:
            self._set_hover_cell(self.rowAt(pos.y()), -1, force=True)

    def eventFilter(self, obj, event):
        if self._hover_mode == "none" or obj is not self.viewport():
            return super().eventFilter(obj, event)
        event_type = event.type()
        if event_type in (QEvent.MouseMove, QEvent.Enter):
            pos = mouse_pos(event)
            index = self.indexAt(pos)
            if index.isValid():
                self._set_hover_cell(index.row(), index.column())
            else:
                self._set_hover_cell(self.rowAt(pos.y()), -1)
        elif event_type in (QEvent.Leave, QEvent.Hide):
            self._set_hover_cell(-1, -1)
        elif event_type == QEvent.Resize:
            self._refresh_hover_from_cursor()
        return super().eventFilter(obj, event)

    def set_select_mode(self, mode: str) -> 'XTableWidget':
        """切换选中粒度："row" 整行 / "cell" 单元格。"""
        value = "cell" if str(mode).lower() == "cell" else "row"
        if value == self._select_mode:
            return self
        self._select_mode = value
        self.clearSelection()
        self.setSelectionBehavior(
            QAbstractItemView.SelectRows if value == "row" else QAbstractItemView.SelectItems
        )
        self.viewport().update()
        return self

    def set_hover_mode(self, mode: str) -> 'XTableWidget':
        """切换悬停粒度："row" / "cell" / "none"。"""
        value = str(mode).lower()
        if value not in ("row", "cell", "none"):
            value = "none"
        if value == self._hover_mode:
            return self
        self._hover_mode = value
        self._row_hover = value == "row"
        self.viewport().setMouseTracking(value != "none")
        self._hover_row = -1
        self._hover_col = -1
        self.viewport().update()
        return self

    def _get_style_value(self, style: Union[Style, str]) -> str:
        """获取样式值，支持枚举和字符串

        Args:
            style: 样式，可以是 Style 枚举或字符串

        Returns:
            str: 样式字符串值
        """
        if isinstance(style, self.Style):
            return style.value
        return style

    def _init_ui(self, style: Union[Style, str], row_height: int = 48):
        """初始化表格基本属性"""
        self.setShowGrid(False)
        self.setFocusPolicy(Qt.NoFocus)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionBehavior(
            QAbstractItemView.SelectRows if self._select_mode == "row" else QAbstractItemView.SelectItems
        )
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        # 斑马纹由 delegate 绘制，避免逐格拼接出现竖缝
        self.setAlternatingRowColors(False)
        self.viewport().setMouseTracking(self._hover_mode != "none")

        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.Interactive)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(row_height)
        self.set_style_type(style)

    def _init_empty_state(self):
        """初始化空状态"""
        self._empty_widget = QWidget(self.viewport())
        self._empty_widget.setVisible(False)
        self._empty_widget.setObjectName("table-empty-widget")
        self._empty_widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_widget.setGeometry(self.viewport().rect())

        layout = QVBoxLayout(self._empty_widget)
        layout.setSpacing(20)
        layout.setAlignment(Qt.AlignCenter)

        self._empty_icon = XImage(
            source=self._empty_icon_pixmap(),
            min_size=32)
        self._empty_icon.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_label = XLabel(tr("Empty Data"))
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

    def _empty_icon_pixmap(self):
        """按当前控件所在屏幕的 DPR 生成空状态图标。"""
        return XIcon.get(
            name=IconName.EMOTION_HAPPY,
            color=XColor.TERTIARY,
            size=32,
        ).pixmap(target=self)

    def _refresh_empty_icon(self, *args):
        if not hasattr(self, "_empty_icon"):
            return
        pixmap = self._empty_icon_pixmap()
        if pixmap is not None and not pixmap.isNull():
            self._empty_icon.set_source(pixmap)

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
        """更新空状态显示"""
        self._empty_widget.setVisible(self.rowCount() == 0)
        self.viewport().update()

    def resizeEvent(self, event):
        """重写 resizeEvent，调整空状态器位置"""
        super().resizeEvent(event)
        self._empty_widget.setGeometry(self.viewport().rect())
        self.viewport().update()
        self._refresh_hover_from_cursor()

    def setRowCount(self, rows: int):
        """重写 setRowCount，更新空状态"""
        super().setRowCount(rows)
        self._update_empty_state()

    def setItem(self, row: int, column: int, item: QTableWidgetItem):
        """重写 setItem 方法，应用默认对齐方式"""
        try:
            if item.textAlignment() == 0:
                item.setTextAlignment(self.default_alignment)
            super().setItem(row, column, item)
        except Exception as e:
            print(f"设置单元格数据错误: {e}")

    def set_alignment(self, alignment: Qt.Alignment) -> 'XTableWidget':
        """设置表格内容对齐方式

        Args:
            alignment: 对齐方式，如 Qt.AlignCenter

        Returns:
            XTableWidget: 返回自身以支持链式调用
        """
        self.default_alignment = alignment
        self.horizontalHeader().setDefaultAlignment(alignment)

        for row in range(self.rowCount()):
            for col in range(self.columnCount()):
                item = self.item(row, col)
                if item:
                    item.setTextAlignment(alignment)
        return self

    def set_column_widths(self, widths: list) -> 'XTableWidget':
        """设置列宽度

        Args:
            widths: 列宽列表，-1 表示自动拉伸

        Returns:
            XTableWidget: 返回自身以支持链式调用

        Example:
            >>> table.set_column_widths([100, -1, 80, 120])
        """
        self.horizontalHeader().setStretchLastSection(False)

        for col, width in enumerate(widths):
            if width == -1:
                self.horizontalHeader().setSectionResizeMode(col, QHeaderView.Stretch)
            else:
                self.horizontalHeader().setSectionResizeMode(col, QHeaderView.Fixed)
                self.setColumnWidth(col, width)
        return self

    def set_headers(self, headers: list) -> 'XTableWidget':
        """设置表头

        Args:
            headers: 表头文本列表

        Returns:
            XTableWidget: 返回自身以支持链式调用
        """
        self._i18n_header_keys = headers
        self.setColumnCount(len(headers))
        self.retranslateUi()
        return self

    def set_style_type(self, style: Union[Style, str]) -> 'XTableWidget':
        """设置表格样式类型

        Args:
            style: 样式类型，可以是 Style 枚举或字符串
                - Style.DEFAULT 或 "default": 默认样式
                - Style.STRIPED 或 "striped": 斑马纹样式

        Returns:
            XTableWidget: 返回自身以支持链式调用

        Example:
            >>> table.set_style_type(XTableWidget.Style.STRIPED)  # 使用枚举
            >>> table.set_style_type("striped")  # 使用字符串
        """
        style_value = self._get_style_value(style)

        if style_value == "striped":
            self.setObjectName("xtablewidget-striped")
        else:
            self.setObjectName("xtablewidget-default")
        self.viewport().update()

        return self

    def set_row_height(self, height: int) -> 'XTableWidget':
        """设置行高

        Args:
            height: 行高，单位为像素

        Returns:
            XTableWidget: 返回自身以支持链式调用

        Example:
            >>> table.set_row_height(48)
        """
        self.verticalHeader().setDefaultSectionSize(height)
        return self

    def paintEvent(self, event):
        super().paintEvent(event)
        self._paint_row_tail()
        self._paint_state_bars()
        self._paint_row_separators()

    def _paint_row_tail(self):
        """补最后一列右侧的留白：单元格由 delegate 铺色，留白没有 item 可画。"""
        if self._select_mode != "row" or self.rowCount() <= 0:
            return
        model = self.selectionModel()
        header = self.horizontalHeader()
        if model is None or header is None:
            return
        viewport = self.viewport()
        left = header.length() - self.horizontalScrollBar().value()
        if left >= viewport.width():
            return
        left = max(0, left)
        first = self.rowAt(0)
        last = self.rowAt(max(0, viewport.height() - 1))
        if first < 0:
            first = 0
        if last < 0:
            last = self.rowCount() - 1
        painter = QPainter(viewport)
        painter.setPen(Qt.NoPen)
        try:
            for row in range(max(0, first), min(self.rowCount(), last + 1)):
                color = self._row_fill_color(row, model.isRowSelected(row, QModelIndex()))
                if color is None:
                    continue
                rect = self._visible_row_rect(row)
                if rect.isEmpty():
                    continue
                painter.fillRect(
                    QRect(left, rect.top(), viewport.width() - left, rect.height()),
                    color,
                )
        finally:
            painter.end()

    def _paint_state_bars(self):
        """选中指示条：行模式画在行首，单元格模式画在选中格左侧。"""
        model = self.selectionModel()
        if model is None or not model.hasSelection():
            return
        color = theme_manager.semantic_qcolor("icon.active")
        if color is None:
            return
        viewport = self.viewport()
        painter = QPainter(viewport)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        try:
            if self._select_mode == "row":
                rects = [self._visible_row_rect(index.row()) for index in model.selectedRows()]
            else:
                # 多格选中时每行只给最左侧的格画一条指示条
                leftmost = {}
                for index in model.selectedIndexes():
                    current = leftmost.get(index.row())
                    if current is None or index.column() < current.column():
                        leftmost[index.row()] = index
                rects = [self.visualRect(index) for index in leftmost.values()]
            for rect in rects:
                if rect.isEmpty():
                    continue
                inset = max(4, int(round(rect.height() * 0.2)))
                bar_height = rect.height() - inset * 2
                if bar_height <= 0:
                    continue
                painter.drawRoundedRect(
                    QRectF(rect.left() + 2, rect.top() + inset, 3, bar_height),
                    1.5,
                    1.5,
                )
        finally:
            painter.end()

    def _paint_row_separators(self):
        """行间分割线：1 物理像素，跟随滚动位置绘制。"""
        rows = self.rowCount()
        if rows <= 1 or self.objectName() == "xtablewidget-striped":
            return
        viewport = self.viewport()
        painter = QPainter(viewport)
        try:
            color = theme_manager.semantic_color(
                "border.row",
                theme_manager.semantic_color("border.subtle", theme_manager.color("border.default")),
            )
            dpr = float(painter.device().devicePixelRatioF() or 1.0)
            width = viewport.width()
            height = viewport.height()
            for row in range(rows - 1):
                y = self.rowViewportPosition(row) + self.rowHeight(row) - 1
                if 0 <= y < height:
                    draw_hairline(painter, 0, width, y, color, dpr)
        finally:
            painter.end()

    def changeEvent(self, event):
        """监听 I18nManager 发出的 LanguageChange 事件"""
        if event.type() == QEvent.LanguageChange:
            self.retranslateUi()
        super().changeEvent(event)

    def retranslateUi(self):
        """当语言切换或文本更新时调用 / 翻译表头"""
        if not self._i18n_header_keys:
            super().setHorizontalHeaderLabels([])
            return
        translated_labels = [XI18N.x_tr(key) for key in self._i18n_header_keys]
        super().setHorizontalHeaderLabels(translated_labels)
