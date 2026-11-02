"""列表项统一绘制。

QListWidget/QListView 的 QSS ``::item { padding }`` 不会移动文本，
因此左右留白与分隔线缩进由 delegate 在这里统一处理。
"""

from ..utils.qt_compat import Qt, QPainter, QPen, QColor, QIcon, QRect, QSize, QStyle
from ..theme import theme_manager


def _spacing_px(key: str, default: int) -> int:
    try:
        raw = theme_manager.spacing.get(key, f"{default}px")
        return int(round(float(str(raw).replace("px", "").strip())))
    except (TypeError, ValueError):
        return default


def paint_item(
        painter: QPainter,
        option,
        index,
        *,
        separator: bool = False,
        alternate_bg=None,
        hover_bg=None,
        selected_bg=None,
        selected_hover_bg=None,
        text_color=None,
        selected_text_color=None,
):
    """绘制带左右留白的列表项，可选底部缩进分隔线。"""
    rect = option.rect
    selected = bool(option.state & QStyle.State_Selected)
    hovered = bool(option.state & QStyle.State_MouseOver)
    enabled = bool(option.state & QStyle.State_Enabled)

    painter.save()

    if alternate_bg is not None:
        painter.fillRect(rect, QColor(alternate_bg))

    if selected:
        bg = selected_hover_bg if hovered and selected_hover_bg is not None else selected_bg
        if bg is not None:
            painter.fillRect(rect, QColor(bg))
    elif hovered and hover_bg is not None:
        painter.fillRect(rect, QColor(hover_bg))

    padding = _spacing_px("m", 12)
    icon_spacing = _spacing_px("s", 8)
    text_left = rect.left() + padding

    icon = index.data(Qt.DecorationRole)
    if isinstance(icon, QIcon) and not icon.isNull():
        icon_size = option.decorationSize
        if icon_size.isEmpty():
            icon_size = QSize(16, 16)
        icon_rect = QRect(
            text_left,
            rect.top() + (rect.height() - icon_size.height()) // 2,
            icon_size.width(),
            icon_size.height(),
        )
        mode = QIcon.Normal if enabled else QIcon.Disabled
        icon.paint(painter, icon_rect, Qt.AlignCenter, mode, QIcon.Off)
        text_left = icon_rect.right() + 1 + icon_spacing

    text = index.data(Qt.DisplayRole)
    text = "" if text is None else str(text)
    text_right = rect.right() - padding
    text_width = max(0, text_right - text_left + 1)

    if text_width > 0:
        color = text_color or theme_manager.colors.text_1
        if not enabled:
            color = theme_manager.colors.text_disabled
        elif selected and selected_text_color:
            color = selected_text_color

        painter.setFont(option.font)
        painter.setPen(QColor(color))
        elided = painter.fontMetrics().elidedText(text, Qt.ElideRight, text_width)
        painter.drawText(
            QRect(text_left, rect.top(), text_width, rect.height()),
            Qt.AlignLeft | Qt.AlignVCenter,
            elided,
        )

    painter.restore()

    if separator:
        model = index.model()
        if model is not None and index.row() < model.rowCount() - 1:
            x1 = rect.left() + padding
            x2 = rect.right() - padding
            if x1 < x2:
                painter.save()
                pen = QPen(QColor(theme_manager.colors.border))
                pen.setWidth(1)
                painter.setPen(pen)
                painter.drawLine(x1, rect.bottom(), x2, rect.bottom())
                painter.restore()
