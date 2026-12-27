"""
Navigation Tree Component 导航树组件
基于 QTreeWidget 的树形导航菜单，支持多级菜单、图标、徽标、状态点、
导航/展开分离、搜索过滤和状态恢复。
"""

import warnings

from ..utils.qt_compat import (
    QRect, QStyledItemDelegate, QStyle, QTreeWidget, QTreeWidgetItem, QFrame,
    QPainter, QColor, QBrush, Qt, Signal, QSize, QRectF, QEvent, QWidget,
    QVBoxLayout, QPoint, get_text_width, mouse_pos,
)

from ..theme import theme_manager
from ..icon import XIcon, IconName
from ..i18n import XI18N
from ..xenum import XColor
from .label import XLabel


_ID_ROLE = Qt.UserRole
_ICON_ROLE = Qt.UserRole + 1
_CONFIG_ROLE = Qt.UserRole + 2
_NAVIGABLE_ROLE = Qt.UserRole + 3
_VISIBLE_ROLE = Qt.UserRole + 4


def _normalize_id(value):
    """将节点 ID 统一为字符串；空值表示纯分组节点。"""
    if value is None or value == "":
        return ""
    return str(value)


def _theme_color(value, fallback="text.primary"):
    """把 XColor、主题色名或十六进制颜色转换为 QColor。"""
    if isinstance(value, XColor):
        value = value.value
    if isinstance(value, QColor):
        return QColor(value)
    if isinstance(value, str):
        themed = theme_manager.color(value, None)
        if themed:
            color = QColor(themed)
            if color.isValid():
                return color
            semantic = theme_manager.semantic_qcolor(value)
            if semantic is not None:
                return semantic
        if value.startswith("#"):
            return QColor(value)
    semantic = theme_manager.semantic_qcolor(fallback)
    return semantic if semantic is not None else QColor(theme_manager.color(fallback, "#4e5969"))


class XNavTreeDelegate(QStyledItemDelegate):
    """导航树自定义绘制代理。"""

    def __init__(self, tree_widget):
        super().__init__(tree_widget)
        self.tree = tree_widget

    def _level(self, index):
        level = 0
        parent = index.parent()
        while parent.isValid():
            level += 1
            parent = parent.parent()
        return level

    def _badge_text(self, config):
        badge = config.get("badge")
        if badge is None:
            return ""
        if isinstance(badge, dict):
            value = badge.get("text", "")
        else:
            value = badge
        return "" if value is None else str(value)

    def _draw_icon(self, painter, icon_name, color, size, rect):
        """按当前画布 DPR 绘制图标，避免 QIcon 选错画布后裁切。"""
        dpr = max(0.1, float(painter.device().devicePixelRatioF() or 1.0))
        pixmap = XIcon.get(name=icon_name, color=color, size=size).pixmap(dpr=dpr)
        if pixmap is not None and not pixmap.isNull():
            target = QRectF(rect)
            source = QRectF(0, 0, pixmap.width(), pixmap.height())
            painter.drawPixmap(target, pixmap, source)

    def paint(self, painter: QPainter, option, index):
        """绘制导航项、徽标、状态点和展开箭头。"""
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)

        config = index.data(_CONFIG_ROLE) or {}
        if not isinstance(config, dict):
            config = {}
        text_key = index.data(Qt.DisplayRole) or ""
        text = XI18N.x_tr(text_key) or ""
        icon_name = index.data(_ICON_ROLE)
        navigable = bool(index.data(_NAVIGABLE_ROLE))
        is_enabled = bool(option.state & QStyle.State_Enabled)
        is_selected = bool(option.state & QStyle.State_Selected) and navigable and is_enabled
        is_hovered = bool(option.state & QStyle.State_MouseOver) and is_enabled
        is_expanded = bool(option.state & QStyle.State_Open)
        has_children = self.tree.model().hasChildren(index)
        level = self._level(index)
        indent = max(0, int(self.tree.indent))

        bg_rect = option.rect.adjusted(4, 2, -4, -2)
        if bg_rect.width() <= 0 or bg_rect.height() <= 0:
            painter.restore()
            return

        if is_selected:
            bg_color = theme_manager.semantic_qcolor("fill.selected", theme_manager.color("primary"))
            if bg_color is not None:
                painter.setBrush(QBrush(bg_color))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(bg_rect, 6, 6)
        elif is_hovered:
            bg_color = theme_manager.semantic_qcolor("fill.hover", theme_manager.color("text.primary"))
            if bg_color is not None:
                painter.setBrush(QBrush(bg_color))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(bg_rect, 6, 6)

        if is_selected:
            painter.setBrush(QBrush(QColor(theme_manager.color("primary"))))
            painter.setPen(Qt.NoPen)
            bar_rect = QRectF(bg_rect.x(), bg_rect.y() + 8, 3, bg_rect.height() - 16)
            painter.drawRoundedRect(bar_rect, 1.5, 1.5)

        text_color = theme_manager.semantic_qcolor("text.disabled") if not is_enabled else (
            theme_manager.color("primary") if is_selected else theme_manager.semantic_qcolor("text.primary")
        )
        icon_color = "text.disabled" if not is_enabled else (
            "primary" if is_selected else "text.primary"
        )

        font = theme_manager.get_font_px(self.tree.text_size, "weight_medium")
        painter.setFont(font)
        metrics = painter.fontMetrics()

        content_x = bg_rect.x() + 8 + level * indent
        icon_size = max(1, int(self.tree.icon_size))
        icon_rect = QRect(
            content_x,
            bg_rect.y() + (bg_rect.height() - icon_size) // 2,
            icon_size,
            icon_size,
        )
        text_x = content_x + (icon_size + 8 if icon_name else 0)

        right_edge = bg_rect.right() - 8
        arrow_rect = None
        if has_children:
            arrow_size = 12
            arrow_rect = QRect(
                right_edge - arrow_size,
                bg_rect.center().y() - arrow_size // 2,
                arrow_size,
                arrow_size,
            )
            right_edge = arrow_rect.left() - 6

        status = config.get("status")
        status_rect = None
        if status:
            status_size = 7
            status_rect = QRect(
                right_edge - status_size,
                bg_rect.center().y() - status_size // 2,
                status_size,
                status_size,
            )
            right_edge = status_rect.left() - 6

        badge_text = self._badge_text(config)
        badge_rect = None
        badge_color = None
        if badge_text:
            badge_config = config.get("badge")
            badge_color_value = badge_config.get("color", "primary") if isinstance(badge_config, dict) else "primary"
            badge_color = _theme_color(badge_color_value, "primary")
            badge_font = theme_manager.get_font_px(max(9, self.tree.text_size - 2), "weight_medium")
            painter.setFont(badge_font)
            badge_metrics = painter.fontMetrics()
            badge_width = min(72, max(16, get_text_width(badge_metrics, badge_text) + 12))
            badge_height = min(18, max(14, bg_rect.height() - 8))
            badge_rect = QRect(
                right_edge - badge_width,
                bg_rect.center().y() - badge_height // 2,
                badge_width,
                badge_height,
            )
            right_edge = badge_rect.left() - 6
            painter.setFont(font)

        text_width = max(0, right_edge - text_x)
        text_rect = QRect(text_x, bg_rect.y(), text_width, bg_rect.height())
        elided = metrics.elidedText(str(text), Qt.ElideRight, text_width)
        painter.setPen(QColor(text_color))
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, elided)

        if icon_name:
            self._draw_icon(painter, icon_name, icon_color, icon_size, icon_rect)

        if badge_rect is not None:
            badge_bg = QColor(badge_color)
            badge_bg.setAlphaF(0.14)
            painter.setBrush(QBrush(badge_bg))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(badge_rect, badge_rect.height() / 2, badge_rect.height() / 2)
            painter.setPen(QColor(badge_color))
            painter.setFont(theme_manager.get_font_px(max(9, self.tree.text_size - 2), "weight_medium"))
            painter.drawText(badge_rect, Qt.AlignCenter, badge_text)

        if status_rect is not None:
            painter.setBrush(QBrush(_theme_color(status, "success")))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(status_rect)

        if arrow_rect is not None:
            arrow_icon_name = IconName.DOWN if is_expanded else IconName.RIGHT
            arrow_color = "text.disabled" if not is_enabled else (
                "primary" if (is_hovered or is_selected) else "text.primary"
            )
            self._draw_icon(painter, arrow_icon_name, arrow_color, 12, arrow_rect)

        painter.restore()

    def sizeHint(self, option, index):
        """返回推荐尺寸。"""
        return QSize(200, self.tree.item_height)


class XNavTree(QTreeWidget):
    """复杂导航树组件。"""

    changed = Signal(str)
    node_expanded = Signal(str)
    node_collapsed = Signal(str)
    context_menu_requested = Signal(str, QPoint)

    def __init__(
            self,
            indent: int = 16,
            icon_size: int = 16,
            text_size: int = 13,
            parent=None,
            item_height: int = 42,
            empty_text: str = None,
            enable_context_menu: bool = True,
    ):
        """初始化导航树组件。

            Args:
                indent: 每级缩进宽度（像素）。
                icon_size: 导航项图标尺寸。
                text_size: 导航项文本字体大小（像素）。
                parent: 父级组件。
                item_height: 导航项行高。
                empty_text: 空状态文字；默认使用内置翻译。
                enable_context_menu: 是否启用右键菜单信号。
            """
        super().__init__(parent)
        self.indent = max(0, int(indent))
        self.icon_size = max(1, int(icon_size))
        self.text_size = max(1, int(text_size))
        self.item_height = max(20, int(item_height))
        self._empty_text_custom = empty_text
        self._empty_text = empty_text or XI18N.x_tr("No Data")
        self._filter_empty_text = empty_text or XI18N.x_tr("No matching navigation items")

        self._items = {}
        self._current_id = None
        self._active_item = None
        self._arrow_clicked = False
        self._suppress_signals = 0
        self._filter_snapshot = None
        self._filter_text = ""

        self._init_ui()
        self._init_empty_state()
        self._enable_context_menu = bool(enable_context_menu)
        if self._enable_context_menu:
            self.setContextMenuPolicy(Qt.CustomContextMenu)
            self.customContextMenuRequested.connect(self._on_context_menu_requested)
        theme_manager.theme_changed.connect(self._on_theme_updated)
        self._update_empty_state()

    def _init_ui(self):
        """初始化界面。"""
        self.setObjectName("xnavtree")
        self.setColumnCount(1)
        self.setHeaderHidden(True)
        self.setFrameShape(QFrame.NoFrame)
        # 缩进完全由 Delegate 计算，避免 QTreeView 默认缩进叠加。
        self.setIndentation(0)
        self.setMouseTracking(True)
        self.setRootIsDecorated(False)
        self.setUniformRowHeights(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.delegate = XNavTreeDelegate(self)
        self.setItemDelegate(self.delegate)

        self.itemClicked.connect(self._on_item_clicked)
        self.itemActivated.connect(self._on_item_activated)
        self.itemExpanded.connect(self._on_item_expanded)
        self.itemCollapsed.connect(self._on_item_collapsed)

    def _init_empty_state(self):
        """初始化空状态覆盖层。"""
        self._empty_widget = QWidget(self.viewport())
        self._empty_widget.setObjectName("xnavtree-empty")
        self._empty_widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._empty_widget.setGeometry(self.viewport().rect())
        self._empty_widget.setVisible(False)

        layout = QVBoxLayout(self._empty_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignCenter)

        self._empty_label = XLabel(
            self._empty_text,
            style=XLabel.Style.SECONDARY,
            alignment=Qt.AlignCenter,
            selectable=False,
        )
        self._empty_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addStretch()
        layout.addWidget(self._empty_label)
        layout.addStretch()

    def _on_theme_updated(self, theme_name):
        """主题切换处理。"""
        self.viewport().update()

    def _on_context_menu_requested(self, pos):
        """转发导航项右键菜单请求。"""
        item = self.itemAt(pos)
        if item is None:
            return
        item_id = _normalize_id(item.data(0, _ID_ROLE))
        if item_id:
            self.context_menu_requested.emit(item_id, self.mapToGlobal(pos))

    def _on_item_clicked(self, item, column):
        """处理鼠标点击：箭头只展开，文字按导航配置处理。"""
        arrow_clicked = self._arrow_clicked
        self._arrow_clicked = False
        if arrow_clicked:
            self._toggle_item(item)
            self._restore_active_selection()
            return
        self._activate_item(item)

    def _on_item_activated(self, item, column):
        """处理双击或键盘激活。"""
        self._activate_item(item)

    def _on_item_expanded(self, item):
        self._emit_expansion_signal(item, True)

    def _on_item_collapsed(self, item):
        self._emit_expansion_signal(item, False)

    def _emit_expansion_signal(self, item, expanded):
        if self._suppress_signals:
            return
        item_id = _normalize_id(item.data(0, _ID_ROLE))
        if item_id:
            signal = self.node_expanded if expanded else self.node_collapsed
            signal.emit(item_id)

    def _toggle_item(self, item):
        """展开或折叠节点。"""
        if item.childCount() <= 0:
            return
        item.setExpanded(not item.isExpanded())

    def _activate_item(self, item):
        """激活一个导航节点；非导航父节点只展开/折叠。"""
        if item is None or not self._item_enabled(item):
            return
        item_id = _normalize_id(item.data(0, _ID_ROLE))
        navigable = bool(item.data(0, _NAVIGABLE_ROLE))

        if not navigable:
            if item.childCount() > 0:
                self._toggle_item(item)
            self._restore_active_selection()
            return

        if not item_id:
            return

        changed = self._current_id != item_id
        self._active_item = item
        self._current_id = item_id
        self.setCurrentItem(item)
        if not item.isSelected():
            item.setSelected(True)
        parent = item.parent()
        while parent is not None:
            parent.setExpanded(True)
            parent = parent.parent()
        self.viewport().update()
        if changed:
            self.changed.emit(item_id)

    def _restore_active_selection(self):
        """分组节点被点击后，把选中态恢复到当前导航项。"""
        if self._active_item is not None:
            try:
                parent = self._active_item.parent()
                while parent is not None:
                    if not parent.isExpanded():
                        # 祖先已收起：setCurrentItem 会展开祖先导致分组收不起来，
                        # 只恢复选中高亮，并清掉被点击分组行的选中态
                        self.clearSelection()
                        self._active_item.setSelected(True)
                        return
                    parent = parent.parent()
                self.setCurrentItem(self._active_item)
                self._active_item.setSelected(True)
                return
            except RuntimeError:
                self._active_item = None
        self.clearSelection()

    @staticmethod
    def _item_enabled(item):
        return bool(item.flags() & Qt.ItemIsEnabled)

    def _hit_arrow(self, item, pos):
        """判断鼠标是否点在节点的展开箭头上。"""
        if item is None or item.childCount() <= 0 or not self._item_enabled(item):
            return False
        row_rect = self.visualItemRect(item)
        bg_rect = row_rect.adjusted(4, 2, -4, -2)
        arrow_left = bg_rect.right() - 12 - 8
        return (
            bg_rect.top() <= pos.y() <= bg_rect.bottom()
            and arrow_left - 2 <= pos.x() <= bg_rect.right()
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = mouse_pos(event)
            item = self.itemAt(pos)
            self._arrow_clicked = self._hit_arrow(item, pos)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        self._arrow_clicked = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self._activate_item(self.currentItem())
            event.accept()
            return
        super().keyPressEvent(event)

    def _walk_items(self, callback, parent=None):
        """遍历所有节点。"""
        if parent is None:
            items = [self.topLevelItem(i) for i in range(self.topLevelItemCount())]
        else:
            items = [parent.child(i) for i in range(parent.childCount())]
        for item in items:
            callback(item)
            self._walk_items(callback, item)

    def _add_node(self, cfg, parent):
        """添加单个节点。"""
        config = dict(cfg or {})
        children = config.get("children") or []
        item_id = _normalize_id(config.get("id"))
        config["id"] = item_id
        if "navigable" not in config:
            config["navigable"] = not bool(children)
        config.setdefault("visible", True)
        config.setdefault("disabled", False)

        item = QTreeWidgetItem(parent)
        item.setData(0, _ID_ROLE, item_id)
        item.setData(0, _ICON_ROLE, config.get("icon") or "")
        item.setData(0, _CONFIG_ROLE, config)
        item.setData(0, _NAVIGABLE_ROLE, bool(config.get("navigable")))
        item.setData(0, _VISIBLE_ROLE, bool(config.get("visible")))

        if item_id:
            if item_id in self._items:
                warnings.warn(
                    f"XNavTree: duplicate item id {item_id!r}",
                    RuntimeWarning,
                    stacklevel=2,
                )
            self._items[item_id] = item

        self._apply_item_config(item, config)
        for child_cfg in children:
            self._add_node(child_cfg, item)
        item.setExpanded(bool(config.get("expanded", bool(children))))
        return item

    def _update_snapshot_hidden(self, item, visible):
        """过滤期间修改可见性时，同步过滤前的隐藏状态。"""
        if self._filter_snapshot is None or item not in self._filter_snapshot:
            return
        expanded, _ = self._filter_snapshot[item]
        self._filter_snapshot[item] = (expanded, not bool(visible))

    def _apply_item_config(self, item, config):
        """将节点配置同步到 QTreeWidgetItem。"""
        item.setText(0, str(config.get("text") or ""))
        item.setData(0, _ICON_ROLE, config.get("icon") or "")
        item.setData(0, _CONFIG_ROLE, config)
        item.setData(0, _NAVIGABLE_ROLE, bool(config.get("navigable")))
        item.setData(0, _VISIBLE_ROLE, bool(config.get("visible", True)))

        flags = item.flags()
        if config.get("disabled"):
            flags &= ~Qt.ItemIsEnabled
        else:
            flags |= Qt.ItemIsEnabled
        item.setFlags(flags)

        item.setHidden(not bool(config.get("visible", True)))
        if item.childCount() > 0 and "expanded" in config:
            item.setExpanded(bool(config.get("expanded")))
        self._refresh_tooltip(item, config)

    def _refresh_tooltip(self, item, config=None):
        """设置节点 tooltip。"""
        config = config or item.data(0, _CONFIG_ROLE) or {}
        tooltip = config.get("tooltip")
        if tooltip:
            text = XI18N.x_tr(tooltip)
        else:
            text = XI18N.x_tr(item.text(0))
        item.setToolTip(0, text or "")

    def add_item(self, cfg, parent_id=None) -> 'XNavTree':
        """添加单个导航项。"""
        parent = self
        if parent_id is not None:
            parent = self._items.get(_normalize_id(parent_id), self)
        item = self._add_node(cfg, parent)
        if self._filter_text:
            self._snapshot_item(item)
            self.filter_text(self._filter_text)
        self._update_empty_state()
        return self

    def add_item_batch(self, items: list, preserve_state: bool = False) -> 'XNavTree':
        """批量添加导航项；可选择保留当前选中和展开状态。"""
        state = self.save_state() if preserve_state else None
        self._suppress_signals += 1
        try:
            self.clear()
            for cfg in items:
                self._add_node(cfg, self)
        finally:
            self._suppress_signals -= 1
        if state:
            self.restore_state(state)
        self._update_empty_state()
        return self

    def update_item(self, item_id: str, **changes) -> 'XNavTree':
        """更新节点配置；id 和 children 不支持原地修改。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        config = dict(item.data(0, _CONFIG_ROLE) or {})
        safe_changes = {k: v for k, v in changes.items() if k not in ("id", "children")}
        config.update(safe_changes)
        config["id"] = _normalize_id(config.get("id"))
        if "navigable" not in config:
            config["navigable"] = item.childCount() == 0
        self._apply_item_config(item, config)
        if "visible" in safe_changes:
            self._update_snapshot_hidden(item, config.get("visible", True))
        if self._filter_text:
            self.filter_text(self._filter_text)
        self._update_empty_state()
        self.viewport().update()
        return self

    def remove_item(self, item_id: str) -> 'XNavTree':
        """删除节点及其子树。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        removed_ids = []
        self._walk_item(item, lambda node: removed_ids.append(
            _normalize_id(node.data(0, _ID_ROLE))
        ))
        if self._current_id in removed_ids:
            self._current_id = None
            self._active_item = None
        if item.parent() is not None:
            item.parent().removeChild(item)
        else:
            index = self.indexOfTopLevelItem(item)
            if index >= 0:
                self.takeTopLevelItem(index)
        for removed_id in removed_ids:
            if removed_id:
                self._items.pop(removed_id, None)
        self._update_empty_state()
        return self

    def _walk_item(self, item, callback):
        callback(item)
        for i in range(item.childCount()):
            self._walk_item(item.child(i), callback)

    def clear(self):
        """清空所有导航项和状态。"""
        self._items.clear()
        self._current_id = None
        self._active_item = None
        self._filter_snapshot = None
        self._filter_text = ""
        super().clear()
        self._update_empty_state()

    def item_by_id(self, item_id: str):
        """按 ID 获取 QTreeWidgetItem。"""
        return self._items.get(_normalize_id(item_id))

    def get_item(self, item_id: str):
        """按 ID 获取 QTreeWidgetItem（兼容别名）。"""
        return self.item_by_id(item_id)

    def current_id(self):
        """获取当前导航项 ID。"""
        return self._current_id

    def current_item(self):
        """获取当前导航项 QTreeWidgetItem。"""
        return self._active_item

    def set_current_id(self, item_id: str, emit: bool = False) -> 'XNavTree':
        """设置当前导航项；emit=True 时触发 changed。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        self._active_item = item
        self._current_id = _normalize_id(item_id)
        self.setCurrentItem(item)
        item.setSelected(True)
        parent = item.parent()
        while parent is not None:
            parent.setExpanded(True)
            parent = parent.parent()
        self.viewport().update()
        if emit:
            self.changed.emit(self._current_id)
        return self

    def set_item_expanded(self, item_id: str, expanded: bool = True) -> 'XNavTree':
        """设置节点展开状态。"""
        item = self._items.get(_normalize_id(item_id))
        if item is not None:
            item.setExpanded(bool(expanded))
        return self

    def expand_all(self) -> 'XNavTree':
        """展开所有节点。"""
        self._suppress_signals += 1
        try:
            self.expandAll()
        finally:
            self._suppress_signals -= 1
        return self

    def collapse_all(self) -> 'XNavTree':
        """折叠所有节点。"""
        self._suppress_signals += 1
        try:
            self.collapseAll()
        finally:
            self._suppress_signals -= 1
        return self

    def set_item_visible(self, item_id: str, visible: bool) -> 'XNavTree':
        """设置节点可见性。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        config = dict(item.data(0, _CONFIG_ROLE) or {})
        config["visible"] = bool(visible)
        self._apply_item_config(item, config)
        self._update_snapshot_hidden(item, visible)
        if self._filter_text:
            self.filter_text(self._filter_text)
        self._update_empty_state()
        return self

    def set_item_enabled(self, item_id: str, enabled: bool) -> 'XNavTree':
        """设置节点启用状态。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        config = dict(item.data(0, _CONFIG_ROLE) or {})
        config["disabled"] = not bool(enabled)
        self._apply_item_config(item, config)
        self.viewport().update()
        return self

    def set_badge(self, item_id: str, badge) -> 'XNavTree':
        """设置徽标；传 None 隐藏。支持字符串、数字或 {text, color}。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        config = dict(item.data(0, _CONFIG_ROLE) or {})
        if badge is None:
            config.pop("badge", None)
        else:
            config["badge"] = badge
        self._apply_item_config(item, config)
        self.viewport().update()
        return self

    def set_status(self, item_id: str, status: str = None) -> 'XNavTree':
        """设置状态点；支持 success / warning / danger，传 None 隐藏。"""
        item = self._items.get(_normalize_id(item_id))
        if item is None:
            return self
        config = dict(item.data(0, _CONFIG_ROLE) or {})
        if status is None:
            config.pop("status", None)
        else:
            config["status"] = status
        self._apply_item_config(item, config)
        self.viewport().update()
        return self

    def save_state(self) -> dict:
        """保存当前项、展开项和滚动位置。"""
        expanded_ids = []
        self._walk_items(lambda item: expanded_ids.append(
            _normalize_id(item.data(0, _ID_ROLE))
        ) if item.isExpanded() else None)
        return {
            "current": self._current_id,
            "expanded": [item_id for item_id in expanded_ids if item_id],
            "scroll": self.verticalScrollBar().value(),
        }

    def restore_state(self, state: dict) -> 'XNavTree':
        """恢复 save_state() 返回的状态。"""
        if not isinstance(state, dict):
            return self
        self._suppress_signals += 1
        try:
            for item_id in state.get("expanded", []):
                item = self._items.get(_normalize_id(item_id))
                if item is not None:
                    item.setExpanded(True)
        finally:
            self._suppress_signals -= 1
        current = state.get("current")
        if current:
            self.set_current_id(current, emit=False)
        self.verticalScrollBar().setValue(int(state.get("scroll", 0)))
        return self

    def _snapshot_item(self, item):
        """在过滤状态下记录新增节点的过滤前状态。"""
        if self._filter_snapshot is None:
            self._filter_snapshot = {}
        self._walk_item(item, lambda node: self._filter_snapshot.setdefault(
            node, (node.isExpanded(), node.isHidden())
        ))

    def filter_text(self, text: str) -> 'XNavTree':
        """按文本过滤节点；空字符串恢复过滤前状态。"""
        query = (text or "").strip().lower()
        if not query:
            self._restore_filter()
            return self

        if self._filter_snapshot is None:
            self._filter_snapshot = {}
            self._walk_items(lambda item: self._filter_snapshot.__setitem__(
                item, (item.isExpanded(), item.isHidden())
            ))
        self._filter_text = query

        self._suppress_signals += 1
        try:
            for i in range(self.topLevelItemCount()):
                self._filter_item(self.topLevelItem(i), query)
        finally:
            self._suppress_signals -= 1
        self._update_empty_state()
        return self

    def clear_filter(self) -> 'XNavTree':
        """清除搜索过滤。"""
        self._restore_filter()
        return self

    def _filter_item(self, item, query):
        """递归过滤节点，保留匹配节点及其父级。"""
        visible = bool(item.data(0, _VISIBLE_ROLE))
        text = (XI18N.x_tr(item.text(0)) or "").lower()
        matched = visible and query in text
        child_matched = False
        for i in range(item.childCount()):
            child_matched = self._filter_item(item.child(i), query) or child_matched
        show = visible and (matched or child_matched)
        item.setHidden(not show)
        if child_matched:
            item.setExpanded(True)
        return show

    def _restore_filter(self):
        """恢复过滤前的展开和隐藏状态。"""
        if self._filter_snapshot is None:
            return
        self._suppress_signals += 1
        try:
            for item, (expanded, hidden) in self._filter_snapshot.items():
                try:
                    item.setExpanded(expanded)
                    item.setHidden(hidden)
                except RuntimeError:
                    continue
        finally:
            self._suppress_signals -= 1
        self._filter_snapshot = None
        self._filter_text = ""
        self._update_empty_state()

    def set_empty_text(self, text: str) -> 'XNavTree':
        """设置空状态文字。"""
        self._empty_text_custom = text
        self._empty_text = text or XI18N.x_tr("No Data")
        self._filter_empty_text = text or XI18N.x_tr("No matching navigation items")
        self._update_empty_state()
        return self

    def _update_empty_state(self):
        """根据可见节点数量显示/隐藏空状态。"""
        if not hasattr(self, "_empty_widget"):
            return
        has_visible = any(
            not self.topLevelItem(i).isHidden()
            for i in range(self.topLevelItemCount())
        )
        show = not has_visible
        if show:
            text = self._filter_empty_text if self._filter_text else self._empty_text
            self._empty_label.setText(text)
            self._empty_widget.setGeometry(self.viewport().rect())
            self._empty_widget.raise_()
        self._empty_widget.setVisible(show)

    def refresh_i18n(self):
        """刷新所有导航项的翻译、tooltip 和空状态。"""
        self._walk_items(lambda item: self._refresh_tooltip(item))
        if not self._empty_text_custom:
            self._empty_text = XI18N.x_tr("No Data")
            self._filter_empty_text = XI18N.x_tr("No matching navigation items")
        self._update_empty_state()
        self.viewport().update()

    def resizeEvent(self, event):
        """同步空状态覆盖层尺寸。"""
        super().resizeEvent(event)
        if hasattr(self, "_empty_widget"):
            self._empty_widget.setGeometry(self.viewport().rect())

    def changeEvent(self, event):
        """响应语言切换事件。"""
        super().changeEvent(event)
        if event.type() == QEvent.LanguageChange:
            self.refresh_i18n()
