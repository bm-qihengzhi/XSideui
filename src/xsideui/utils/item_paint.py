"""列表项统一绘制。

QListWidget/QListView 共用该绘制器，支持单行、双行和三行布局，
以及右侧徽章、尾部图标、行高覆盖和 DPR 感知图标。
"""

from ..utils.qt_compat import (
    Qt, QPainter, QColor, QIcon, QPixmap, QImage, QRect, QRectF,
    QSize, QStyle, QFont, QFontMetrics,
)
from ..theme import theme_manager
from ..xenum import XColor
from ..icon import XIcon, IconName
from .border import draw_hairline
from .list_item import (
    XListItemRole, XListBadge, DEFAULT_ROW_HEIGHTS, normalize_row_heights,
)


def _spacing_px(key: str, default: int) -> int:
    try:
        raw = theme_manager.spacing.get(key, f"{default}px")
        return int(round(float(str(raw).replace("px", "").strip())))
    except (TypeError, ValueError):
        return default


def _as_text(value) -> str:
    return "" if value is None else str(value)


def _color(value, fallback="text.primary") -> QColor:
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
        color = QColor(value)
        if color.isValid():
            return color
    semantic = theme_manager.semantic_qcolor(fallback)
    return semantic if semantic is not None else QColor(theme_manager.color(fallback, "#4e5969"))


def _alpha(color, alpha: float) -> QColor:
    color = QColor(color)
    color.setAlphaF(max(0.0, min(1.0, float(alpha))))
    return color


def _badge_list(value):
    if not value:
        return []
    if isinstance(value, (str, int)):
        value = [value]
    badges = []
    for item in value:
        if isinstance(item, XListBadge):
            if item.text:
                badges.append(item)
        elif isinstance(item, dict):
            text = item.get("text")
            if text:
                badges.append(XListBadge(str(text), item.get("color", XColor.PRIMARY)))
        elif item is not None:
            badges.append(XListBadge(str(item)))
    return badges


def _icon_pixmap(source, size: int, dpr: float, color):
    """将 DecorationRole / trailing icon 统一转换为 QPixmap。"""
    if source is None:
        return None
    if isinstance(source, QPixmap):
        return source if not source.isNull() else None
    if isinstance(source, QImage):
        return QPixmap.fromImage(source)
    if isinstance(source, QIcon):
        if source.isNull():
            return None
        try:
            return source.pixmap(QSize(size, size), dpr)
        except TypeError:
            return source.pixmap(QSize(size, size))
    if isinstance(source, IconName):
        return XIcon.get(name=source, color=color, size=size).pixmap(dpr=dpr)
    if isinstance(source, str):
        if source.startswith(":") or source.startswith("data:image/") or source.endswith(
                (".png", ".svg", ".jpg", ".jpeg", ".ico", ".bmp")):
            pixmap = QPixmap(source)
            return pixmap if not pixmap.isNull() else None
        return XIcon.get(name=source, color=color, size=size).pixmap(dpr=dpr)
    return None


def _draw_pixmap(painter, pixmap, rect, dpr):
    if pixmap is None or pixmap.isNull():
        return
    target = QRectF(rect)
    source = QRectF(0, 0, pixmap.width(), pixmap.height())
    painter.drawPixmap(target, pixmap, source)


def item_row_height(index, row_heights=None, single_height=None) -> int:
    """计算行高。Qt.SizeHintRole 优先，其次按内容和视图配置。"""
    hint = index.data(Qt.SizeHintRole)
    if isinstance(hint, QSize):
        if hint.height() > 0:
            return hint.height()
    elif isinstance(hint, (tuple, list)) and len(hint) >= 2:
        try:
            if int(hint[1]) > 0:
                return int(hint[1])
        except (TypeError, ValueError):
            pass

    subtitle = _as_text(index.data(XListItemRole.SUBTITLE))
    description = _as_text(index.data(XListItemRole.DESCRIPTION))
    key = "description" if description else ("subtitle" if subtitle else "single")
    heights = normalize_row_heights(row_heights)
    if key == "single" and single_height is not None:
        return max(1, int(single_height))
    return max(1, int(heights.get(key, DEFAULT_ROW_HEIGHTS[key])))


def item_size_hint(index, row_heights=None, single_height=None) -> QSize:
    """供 QStyledItemDelegate.sizeHint() 使用。"""
    return QSize(0, item_row_height(index, row_heights, single_height))


def _line_rects(rect, fonts, spacing):
    heights = [QFontMetrics(font).height() for font in fonts]
    total = sum(heights) + spacing * max(0, len(heights) - 1)
    top = rect.top() + max(6, (rect.height() - total) // 2)
    result = []
    for font, height in zip(fonts, heights):
        result.append(QRect(rect.left(), top, rect.width(), height))
        top += height + spacing
    return result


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
        selection_bar: bool = False,
        selection_bar_color=None,
        row_heights=None,
        single_height=None,
):
    """绘制单行/双行/三行列表项，支持徽章、尾部图标和分隔线。"""
    rect = option.rect
    selected = bool(option.state & QStyle.State_Selected)
    hovered = bool(option.state & QStyle.State_MouseOver)
    enabled = bool(option.state & QStyle.State_Enabled)

    painter.save()
    if not enabled:
        painter.setOpacity(0.5)

    if alternate_bg is not None:
        painter.fillRect(rect, QColor(alternate_bg))

    if selected:
        bg = selected_hover_bg if hovered and selected_hover_bg is not None else selected_bg
        if bg is not None:
            painter.fillRect(rect, QColor(bg))
            if selection_bar:
                bar_color = selection_bar_color or theme_manager.semantic_qcolor("icon.active")
                if bar_color is not None:
                    bar_inset = max(6, int(round(rect.height() * 0.2)))
                    bar_rect = QRectF(
                        rect.left() + 2,
                        rect.top() + bar_inset,
                        3,
                        max(1, rect.height() - bar_inset * 2),
                    )
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(bar_color)
                    painter.drawRoundedRect(bar_rect, 1.5, 1.5)
    elif hovered and hover_bg is not None:
        painter.fillRect(rect, QColor(hover_bg))

    padding = _spacing_px("m", 12)
    icon_spacing = _spacing_px("s", 8)
    dpr = max(0.1, float(painter.device().devicePixelRatioF() or 1.0))

    title = _as_text(index.data(Qt.DisplayRole))
    subtitle = _as_text(index.data(XListItemRole.SUBTITLE))
    description = _as_text(index.data(XListItemRole.DESCRIPTION))
    badges = _badge_list(index.data(XListItemRole.BADGES))
    trailing_icon = index.data(XListItemRole.TRAILING_ICON)
    decoration = index.data(Qt.DecorationRole)

    title_color = _color(text_color, "text.primary") if text_color is not None else theme_manager.semantic_qcolor("text.primary")
    if not enabled:
        title_color = theme_manager.semantic_qcolor("text.disabled")
    elif selected and selected_text_color:
        title_color = _color(selected_text_color, "text.primary")
    subtitle_color = theme_manager.semantic_qcolor("text.secondary")
    description_color = theme_manager.semantic_qcolor("text.tertiary")

    title_font = QFont(option.font)
    if title_font.pixelSize() <= 0:
        title_font = theme_manager.get_font_px(14, "weight_regular")
    subtitle_font = theme_manager.get_font_px(12, "weight_regular")
    description_font = theme_manager.get_font_px(12, "weight_regular")

    lines = []
    if title:
        lines.append((title, title_font, title_color))
    if subtitle:
        lines.append((subtitle, subtitle_font, subtitle_color))
    if description:
        lines.append((description, description_font, description_color))
    if not lines:
        lines.append(("", title_font, title_color))

    icon_size = option.decorationSize
    if icon_size.isEmpty() or icon_size.width() <= 0 or icon_size.height() <= 0:
        icon_size = QSize(16, 16)

    # 先预留右侧的尾部图标和徽章区域。
    right = rect.right() - padding
    trailing_rect = None
    trailing_pixmap = None
    if trailing_icon is not None:
        trailing_size = min(18, max(12, icon_size.height()))
        trailing_rect = QRect(
            right - trailing_size,
            rect.center().y() - trailing_size // 2,
            trailing_size,
            trailing_size,
        )
        trailing_color = (
            theme_manager.color("icon.active")
            if selected else theme_manager.color("icon.secondary")
        )
        trailing_pixmap = _icon_pixmap(trailing_icon, trailing_size, dpr, trailing_color)
        if trailing_pixmap is not None:
            right = trailing_rect.left() - 6

    badge_font = theme_manager.get_font_px(max(9, min(11, title_font.pixelSize() - 3)), "weight_medium")
    badge_metrics = QFontMetrics(badge_font)
    badge_height = min(20, max(16, rect.height() - 16))
    badge_rects = []
    badge_gap = 4
    for badge in badges:
        text = badge.text
        width = min(96, max(24, badge_metrics.horizontalAdvance(text) + 12))
        text = badge_metrics.elidedText(text, Qt.ElideRight, max(1, width - 12))
        if not text:
            continue
        badge_rect = QRect(
            right - width,
            rect.center().y() - badge_height // 2,
            width,
            badge_height,
        )
        badge_rects.append((badge, text, badge_rect))
        right = badge_rect.left() - badge_gap
    if badge_rects:
        right -= 2

    text_left = rect.left() + padding
    text_width = max(0, right - text_left)
    text_rect = QRect(text_left, rect.top(), text_width, rect.height())
    line_rects = _line_rects(text_rect, [line[1] for line in lines], 2)
    icon_color = (
        theme_manager.color("icon.active")
        if selected else theme_manager.color("icon.disabled") if not enabled else theme_manager.color("icon.default")
    )
    icon_pixmap = _icon_pixmap(
        decoration,
        min(icon_size.width(), icon_size.height()),
        dpr,
        icon_color,
    )
    if icon_pixmap is not None:
        draw_icon_size = max(1, min(
            icon_size.width(), icon_size.height(), rect.height() - 8
        ))
        icon_top = line_rects[0].top() if len(lines) > 1 else (
            rect.top() + (rect.height() - draw_icon_size) // 2
        )
        icon_rect = QRect(text_left, icon_top, draw_icon_size, draw_icon_size)
        _draw_pixmap(painter, icon_pixmap, icon_rect, dpr)
        text_left = icon_rect.right() + 1 + icon_spacing
        text_width = max(0, right - text_left)
        text_rect = QRect(text_left, rect.top(), text_width, rect.height())
        line_rects = _line_rects(text_rect, [line[1] for line in lines], 2)
    for (text, font, color), line_rect in zip(lines, line_rects):
        painter.setFont(font)
        painter.setPen(QColor(color))
        metrics = QFontMetrics(font)
        elided = metrics.elidedText(text, Qt.ElideRight, max(0, text_width))
        painter.drawText(line_rect, Qt.AlignLeft | Qt.AlignVCenter, elided)

    for badge, text, badge_rect in badge_rects:
        color = _color(badge.color, "primary")
        painter.setPen(Qt.NoPen)
        painter.setBrush(_alpha(color, 0.14))
        painter.drawRoundedRect(badge_rect, badge_height / 2, badge_height / 2)
        painter.setPen(color)
        painter.setFont(badge_font)
        painter.drawText(badge_rect, Qt.AlignCenter, text)

    if trailing_rect is not None:
        _draw_pixmap(painter, trailing_pixmap, trailing_rect, dpr)

    painter.restore()

    if separator:
        model = index.model()
        if model is not None and index.row() < model.rowCount() - 1:
            x1 = rect.left()
            x2 = rect.right()
            if x1 < x2:
                draw_hairline(
                    painter,
                    x1,
                    x2 + 1,
                    rect.bottom(),
                    theme_manager.semantic_color(
                        "border.row",
                        theme_manager.semantic_color("border.subtle", theme_manager.color("border.default")),
                    ),
                    dpr,
                )
