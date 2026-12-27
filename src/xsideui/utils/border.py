"""设备像素对齐的圆角边框绘制。

QSS 的 ``border`` 以逻辑像素为单位，在 125%/150% 等非整数 DPR 下会被
QStyleSheetStyle 渲染成 1.25/1.5 物理像素的软边，圆角处尤其明显。
本模块用 QPainterPath 在设备像素上绘制 1 物理像素的边框环，保持 125%
缩放的同时让边框清晰。
"""

import math

from ..utils.qt_compat import Qt, QWidget, QPainter, QColor, QPainterPath, QRectF, QPen, QEvent
from ..theme import theme_manager


def theme_radius(key="m", default=6.0) -> float:
    """读取主题圆角（逻辑像素）"""
    try:
        raw = theme_manager.border_radius.get(key, f"{default}px")
        return float(str(raw).replace("px", "").strip())
    except (TypeError, ValueError):
        return float(default)


def alpha_color(color, alpha: float) -> QColor:
    """返回带透明度的 QColor"""
    c = QColor(color)
    if c.isValid():
        c.setAlphaF(max(0.0, min(1.0, float(alpha))))
    return c


def _round_physical(value: float) -> int:
    """按 Qt 常见的半入规则把物理像素坐标取整。"""
    return int(math.floor(float(value) + 0.5))


def _floor_physical(value: float) -> int:
    """向内取整，确保边框不会越过实际可绘制区域。"""
    return int(math.floor(float(value)))


def _snap_rect_physical(rect, dpr: float) -> QRectF:
    """按边框绘制使用的半入规则对齐矩形。"""
    dpr = float(dpr or 1.0)
    if dpr <= 0:
        return QRectF(rect)
    return QRectF(
        _floor_physical(rect.x() * dpr) / dpr,
        _floor_physical(rect.y() * dpr) / dpr,
        _floor_physical(rect.width() * dpr) / dpr,
        _floor_physical(rect.height() * dpr) / dpr,
    )


def snap_width(logical_width: float, dpr: float) -> float:
    """把逻辑描边宽度对齐到整数物理像素，避免 125%/150% 下的软边"""
    dpr = float(dpr or 1.0)
    if dpr <= 0:
        return float(logical_width)
    physical = max(1, int(round(float(logical_width) * dpr)))
    return physical / dpr


def snap_rect(rect, dpr: float) -> QRectF:
    """把矩形对齐到设备像素，避免分数 DPR 下的软边"""
    dpr = float(dpr or 1.0)
    if dpr <= 0:
        return QRectF(rect)
    return QRectF(
        round(rect.x() * dpr) / dpr,
        round(rect.y() * dpr) / dpr,
        round(rect.width() * dpr) / dpr,
        round(rect.height() * dpr) / dpr,
    )


def _normalize_radii(radius):
    """统一为 (左上, 右上, 右下, 左下) 四元组"""
    if isinstance(radius, (tuple, list)):
        values = list(radius) + [0.0] * (4 - len(radius))
        return tuple(float(v or 0) for v in values[:4])
    value = float(radius or 0)
    return (value, value, value, value)


def _corner_path(rect: QRectF, tl: float, tr: float, br: float, bl: float) -> QPainterPath:
    """构建支持四角不同半径的圆角矩形路径"""
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    half_w, half_h = w / 2.0, h / 2.0
    tl = max(0.0, min(tl, half_w, half_h))
    tr = max(0.0, min(tr, half_w, half_h))
    br = max(0.0, min(br, half_w, half_h))
    bl = max(0.0, min(bl, half_w, half_h))

    path = QPainterPath()
    path.moveTo(x + tl, y)
    path.lineTo(x + w - tr, y)
    if tr:
        path.arcTo(x + w - 2 * tr, y, 2 * tr, 2 * tr, 90, -90)
    path.lineTo(x + w, y + h - br)
    if br:
        path.arcTo(x + w - 2 * br, y + h - 2 * br, 2 * br, 2 * br, 0, -90)
    path.lineTo(x + bl, y + h)
    if bl:
        path.arcTo(x, y + h - 2 * bl, 2 * bl, 2 * bl, 270, -90)
    path.lineTo(x, y + tl)
    if tl:
        path.arcTo(x, y, 2 * tl, 2 * tl, 180, -90)
    path.closeSubpath()
    return path


def _device_pixel_ratio(painter: QPainter) -> float:
    try:
        return float(painter.device().devicePixelRatioF())
    except (AttributeError, TypeError):
        return 1.0


def _snapped_border_geometry(rect, dpr, width_px, radii):
    """返回边框中心线矩形与圆角半径，全部对齐到物理像素。"""
    dpr = float(dpr or 1.0)
    if dpr <= 0:
        dpr = 1.0

    source = QRectF(rect)
    x = _floor_physical(source.x() * dpr)
    y = _floor_physical(source.y() * dpr)
    w = max(1, _floor_physical(source.width() * dpr))
    h = max(1, _floor_physical(source.height() * dpr))

    width_px = max(1, _round_physical(width_px))
    width_px = min(width_px, max(1, min(w, h) // 2))

    center = QRectF(
        (x + width_px / 2.0) / dpr,
        (y + width_px / 2.0) / dpr,
        max(0, w - width_px) / dpr,
        max(0, h - width_px) / dpr,
    )

    # 圆角保留浮点物理半径，避免整数化后局部变粗、变深。
    radius_px = tuple(max(0.0, float(value) * dpr) for value in radii)
    center_radii = tuple(
        max(0.0, value - width_px / 2.0) / dpr for value in radius_px
    )
    return center, center_radii


def draw_rounded_border(painter: QPainter, rect, radius, color, width_px=None, width_logical=None):
    """绘制圆角边框环。

    width_px: 明确的物理像素宽度（最高优先级）。
    width_logical: 设计逻辑宽度；未指定 width_px 时按当前 DPR 取整为物理像素。
        都不传时按 1 物理像素绘制，不随 DPR 放大（UI_GUIDELINES §7.5）。
    """
    if color is None:
        return

    dpr = _device_pixel_ratio(painter)
    if width_px is None:
        if width_logical is None:
            width_px = 1
        else:
            width_px = max(1, _round_physical(float(width_logical) * dpr))
    if width_px <= 0:
        return

    radii = _normalize_radii(radius)
    center, center_radii = _snapped_border_geometry(rect, dpr, width_px, radii)
    path = _corner_path(center, *center_radii)

    pen = QPen(QColor(color))
    pen.setWidthF(float(width_px) / dpr)
    pen.setJoinStyle(Qt.RoundJoin)
    pen.setCapStyle(Qt.FlatCap)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)
    painter.restore()


def draw_dashed_border(painter: QPainter, rect, radius, color, width_px=None, width_logical=None):
    """绘制虚线圆角边框（上传区使用）"""
    if color is None:
        return

    dpr = _device_pixel_ratio(painter)
    if width_px is None:
        logical = 2.0 if width_logical is None else float(width_logical)
        width_px = max(1, _round_physical(logical * dpr))
    if width_px <= 0:
        return

    radii = _normalize_radii(radius)
    center, center_radii = _snapped_border_geometry(rect, dpr, width_px, radii)
    path = _corner_path(center, *center_radii)

    t = float(width_px) / dpr
    pen = QPen(QColor(color))
    pen.setWidthF(t)
    pen.setStyle(Qt.DashLine)
    pen.setJoinStyle(Qt.RoundJoin)
    pen.setCapStyle(Qt.FlatCap)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)
    painter.restore()


def draw_hairline(painter: QPainter, x1: float, x2: float, y: float, color, dpr: float = None):
    """在物理像素网格上绘制 1 物理像素水平线。

    QSS 的 1px 边框和逻辑坐标下的 1px 画笔在 125% / 150% 下会占 2 个物理像素，
    列表/表格分隔线统一走这里，保证任意 DPR 都只占 1 个物理像素。

    Args:
        painter: 当前绘制器（逻辑坐标）
        x1 / x2: 线段左右端点（逻辑坐标，x2 为包含端点）
        y: 线段所在的逻辑行
        color: 线色
        dpr: 设备像素比，默认从 painter 读取
    """
    ratio = float(dpr if dpr is not None else _device_pixel_ratio(painter))
    if ratio <= 0:
        ratio = 1.0
    left = int(round(min(x1, x2) * ratio))
    right = int(round(max(x1, x2) * ratio))
    width = max(1, right - left)
    top = int(math.floor(float(y) * ratio))

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.scale(1.0 / ratio, 1.0 / ratio)
    painter.fillRect(QRectF(left, top, width, 1), QColor(color))
    painter.restore()


SIZE_RADIUS_KEY = {"large": "l", "default": "m", "small": "s", "mini": "s"}


def input_state_color(widget):
    """输入类控件的状态边框色：disabled / focus / hover / normal"""
    if not widget.isEnabled():
        return theme_manager.semantic_color("border.disabled", theme_manager.color("border.default"))
    if widget.hasFocus():
        return theme_manager.semantic_color("border.focus", theme_manager.color("primary"))
    if widget.underMouse():
        return theme_manager.semantic_color("border.hover", theme_manager.color("text.secondary"))
    return theme_manager.semantic_color("border.default", theme_manager.color("border.default"))


def install_input_border(widget, radius=None):
    """为输入类控件安装状态感知的设备像素边框"""
    if radius is None:
        def radius():
            size = getattr(widget, "_size_value", "default")
            return theme_radius(SIZE_RADIUS_KEY.get(size, "m"))

    return XBorderOverlay(
        widget,
        radius=radius,
        color=lambda: input_state_color(widget),
    )


class XBorderOverlay(QWidget):
    """覆盖在控件最上层的圆角边框层（鼠标穿透）

    radius / color / dashed 支持传入值或可调用对象；可调用对象在每次
    重绘时求值，便于跟随 hover/focus/disabled 等状态。
    """

    def __init__(self, parent, radius=6.0, color=None, width_px=None, width_logical=None, dashed=False, gap=None, top_inset=None):
        super().__init__(parent)
        self._radius = radius
        self._color = color
        self._width_px = width_px
        self._width_logical = width_logical
        self._dashed = dashed
        self._gap = gap
        self._top_inset = top_inset

        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.NoFocus)

        parent.installEventFilter(self)
        try:
            theme_manager.theme_changed.connect(self._on_theme_changed)
        except Exception:
            pass

        self.sync()

    @staticmethod
    def _value(value):
        return value() if callable(value) else value

    def set_radius(self, radius):
        self._radius = radius
        self.update()

    def set_color(self, color):
        self._color = color
        self.update()

    def set_dashed(self, dashed):
        self._dashed = dashed
        self.update()

    def set_gap(self, gap):
        self._gap = gap
        self.update()

    def set_top_inset(self, top_inset):
        self._top_inset = top_inset
        self.update()

    def _on_theme_changed(self, *args):
        self.update()

    def sync(self):
        parent = self.parentWidget()
        if parent is None:
            return
        target = parent.rect()
        if self.geometry() != target:
            self.setGeometry(target)
            self.raise_()
        self.update()

    def eventFilter(self, obj, event):
        if obj is self.parentWidget():
            etype = event.type()
            if etype in (QEvent.Resize, QEvent.Show):
                self.sync()
            elif etype in (
                QEvent.StyleChange,
                QEvent.Polish,
                QEvent.DynamicPropertyChange,
            ):
                # 样式/主题变化只影响绘制（radius/color 在 paint 时懒读），
                # 几何不变，避免全量 setGeometry + raise_ 造成切换卡顿
                self.update()
            elif etype in (
                QEvent.Enter,
                QEvent.Leave,
                QEvent.FocusIn,
                QEvent.FocusOut,
                QEvent.EnabledChange,
                QEvent.MouseButtonPress,
                QEvent.MouseButtonRelease,
            ):
                self.update()
        return False

    def paintEvent(self, event):
        try:
            radius = self._value(self._radius)
            color = self._value(self._color)
            dashed = bool(self._value(self._dashed))
            gap = self._value(self._gap)
            top_inset = self._value(self._top_inset)
        except Exception:
            return

        if color is None:
            return

        painter = QPainter(self)
        if gap is not None:
            dpr = _device_pixel_ratio(painter)
            clip = QPainterPath()
            clip.addRect(QRectF(self.rect()))
            gap_path = QPainterPath()
            gap_path.addRect(_snap_rect_physical(QRectF(gap), dpr))
            painter.setClipPath(clip.subtracted(gap_path))

        draw_rect = QRectF(self.rect())
        if top_inset is not None:
            draw_rect.setTop(draw_rect.top() + max(0.0, float(top_inset)))

        if dashed:
            draw_dashed_border(
                painter, draw_rect, radius, color,
                self._width_px, self._width_logical,
            )
        else:
            draw_rounded_border(
                painter, draw_rect, radius, color,
                self._width_px, self._width_logical,
            )
