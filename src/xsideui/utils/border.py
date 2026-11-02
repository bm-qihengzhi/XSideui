"""设备像素对齐的圆角边框绘制。

QSS 的 ``border`` 以逻辑像素为单位，在 125%/150% 等非整数 DPR 下会被
QStyleSheetStyle 渲染成 1.25/1.5 物理像素的软边，圆角处尤其明显。
本模块用 QPainterPath 在设备像素上绘制 1 物理像素的边框环，保持 125%
缩放的同时让边框清晰。
"""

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


def draw_rounded_border(painter: QPainter, rect, radius, color, width_px=None, width_logical=None):
    """绘制圆角边框环。

    width_px: 明确的物理像素宽度（最高优先级）。
    width_logical: 设计逻辑宽度；未指定 width_px 时按当前 DPR 取整为物理像素，
        保证边框落在整像素网格上。默认 1 逻辑像素。
    """
    if color is None:
        return

    dpr = _device_pixel_ratio(painter)
    if width_px is None:
        logical = 1.0 if width_logical is None else float(width_logical)
        width_px = max(1, int(round(logical * dpr)))
    t = float(width_px) / dpr
    if t <= 0:
        return

    outer = QRectF(rect)
    inner = outer.adjusted(t, t, -t, -t)
    radii = _normalize_radii(radius)
    inner_radii = tuple(max(0.0, r - t) for r in radii)

    outer_path = _corner_path(outer, *radii)
    inner_path = _corner_path(inner, *inner_radii)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.fillPath(outer_path.subtracted(inner_path), QColor(color))
    painter.restore()


def draw_dashed_border(painter: QPainter, rect, radius, color, width_px=None, width_logical=None):
    """绘制虚线圆角边框（上传区使用）"""
    if color is None:
        return

    dpr = _device_pixel_ratio(painter)
    if width_px is None:
        logical = 2.0 if width_logical is None else float(width_logical)
        width_px = max(1, int(round(logical * dpr)))
    t = float(width_px) / dpr
    if t <= 0:
        return

    radii = _normalize_radii(radius)
    inset = t / 2.0
    path = _corner_path(
        QRectF(rect).adjusted(inset, inset, -inset, -inset),
        *(max(0.0, r - inset) for r in radii)
    )

    pen = QPen(QColor(color))
    pen.setWidthF(t)
    pen.setStyle(Qt.DashLine)
    pen.setCapStyle(Qt.FlatCap)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(path)
    painter.restore()


SIZE_RADIUS_KEY = {"large": "l", "default": "m", "small": "s", "mini": "s"}


def input_state_color(widget):
    """输入类控件的状态边框色：disabled / focus / hover / normal"""
    if not widget.isEnabled():
        return theme_manager.colors.border
    if widget.hasFocus():
        return theme_manager.colors.primary
    if widget.underMouse():
        return theme_manager.colors.text_2
    return theme_manager.colors.border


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

    def __init__(self, parent, radius=6.0, color=None, width_px=None, width_logical=1.0, dashed=False, gap=None):
        super().__init__(parent)
        self._radius = radius
        self._color = color
        self._width_px = width_px
        self._width_logical = width_logical
        self._dashed = dashed
        self._gap = gap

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

    def _on_theme_changed(self, *args):
        self.update()

    def sync(self):
        parent = self.parentWidget()
        if parent is None:
            return
        self.setGeometry(parent.rect())
        self.raise_()
        self.update()

    def eventFilter(self, obj, event):
        if obj is self.parentWidget():
            etype = event.type()
            if etype in (
                QEvent.Resize,
                QEvent.Show,
                QEvent.StyleChange,
                QEvent.Polish,
                QEvent.DynamicPropertyChange,
            ):
                self.sync()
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
        except Exception:
            return

        if color is None:
            return

        painter = QPainter(self)
        if gap is not None:
            clip = QPainterPath()
            clip.addRect(QRectF(self.rect()))
            gap_path = QPainterPath()
            gap_path.addRect(QRectF(gap))
            painter.setClipPath(clip.subtracted(gap_path))

        if dashed:
            draw_dashed_border(
                painter, self.rect(), radius, color,
                self._width_px, self._width_logical,
            )
        else:
            draw_rounded_border(
                painter, self.rect(), radius, color,
                self._width_px, self._width_logical,
            )
