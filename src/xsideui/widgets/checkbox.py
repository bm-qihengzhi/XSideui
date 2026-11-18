"""Checkbox Component 复选框组件

支持多种尺寸和颜色，自动适配主题切换，支持国际化。
"""
from typing import Union

from ..utils.qt_compat import QColor, QPainter, QPen, QPainterPath, Qt, Signal, QRectF, QSize, QTimer, \
    QCheckBox, QEvent
from ..utils.border import snap_width, snap_rect

from ..theme.theme import theme_manager
from ..xenum import XColor, XSize
from ..i18n import XI18N

# 常量
UPDATE_INTERVAL = 16  # ~60fps


def _parse_enum_value(value, enum_class):
    """解析枚举值"""
    return value.value if isinstance(value, enum_class) else value


def _parse_color(color):
    """解析颜色"""
    if not color:
        return theme_manager.color("primary")

    if isinstance(color, XColor):
        color = color.value

    color_map = {
        'primary': theme_manager.color("primary"),
        'secondary': theme_manager.semantic_qcolor("text.secondary"),
        'tertiary': theme_manager.semantic_qcolor("text.tertiary"),
        'success': theme_manager.color("success"),
        'warning': theme_manager.color("warning"),
        'danger': theme_manager.color("danger"),
    }

    return color_map.get(color.lower(), color)


class XCheckBox(QCheckBox):
    """复选框组件"""

    clicked = Signal(bool)

    def __init__(
            self,
            text: str = "",
            checked: bool = False,
            size: XSize = XSize.DEFAULT,
            color: Union[XColor, str] = XColor.PRIMARY,
            parent=None
    ):
        """初始化复选框组件。

            Args:
                text: 复选框显示的标签文本。
                checked: 初始选中状态。默认为 False（未选中）。
                size: 组件的尺寸规格。影响复选框图标的大小、间距以及字体大小。
                    通常对应 XSize.SMALL, XSize.DEFAULT, XSize.LARGE 等。
                color: 选中的主题颜色。支持 XColor 枚举或十六进制颜色字符串。
                parent: 父级组件。
            """
        super().__init__(text, parent)
        self.setObjectName("xcheckbox")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._text_key = text
        self._is_pressed = False
        self._is_hover = False
        self._size = _parse_enum_value(size, XSize)
        self._color_name = color
        self._color = _parse_color(color)

        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)

        # 节流定时器
        self._update_timer = QTimer(self)
        self._update_timer.setSingleShot(True)
        self._update_timer.setInterval(UPDATE_INTERVAL)
        self._update_timer.timeout.connect(self.update)

        self._update_size()
        theme_manager.theme_changed.connect(self._on_theme_changed)

        # 初始化国际化
        if text:
            self.retranslateUi()

    def retranslateUi(self):
        """当语言切换或文本更新时调用"""
        if not self._text_key:
            super().setText("")
            return

        # 调用我们刚刚写的适配函数
        translated = XI18N.x_tr(self._text_key)
        super().setText(translated)

    def changeEvent(self, event):
        """监听翻译事件"""
        if event.type() == QEvent.LanguageChange:
            self.retranslateUi()
        super().changeEvent(event)

    def setText(self, text: str):
        """重写 setText，确保外部修改文本时同步更新翻译键"""
        self._text_key = text
        self.retranslateUi()

    def _update_size(self):
        """更新控件尺寸和字体"""
        config = self._get_size_config()
        if not config:
            return

        self.setFixedHeight(config['height'])

        font = theme_manager.get_font_px(config['font_size'], "weight_medium")
        self.setFont(font)

    def _get_size_config(self):
        """获取尺寸配置"""
        return theme_manager.checkbox.get(self._size)

    def _schedule_update(self):
        """调度更新（节流）"""
        self._update_timer.start()

    def set_size(self, size):
        """设置复选框尺寸"""
        size = _parse_enum_value(size, XSize)
        if size in theme_manager.checkbox:
            self._size = size
            self._update_size()
            self._schedule_update()
            self.updateGeometry()
        return self

    def set_color(self, color):
        """设置复选框颜色"""
        self._color_name = color
        self._color = _parse_color(color)
        self._schedule_update()
        return self

    def set_text(self, text: str = None):
        """
        设置复选框文本

        Args:
            text: 普通文本或翻译键

        """
        self._text_key = text
        self.retranslateUi()

    def _get_colors(self):
        """获取当前状态的颜色

        颜色状态：
        - 禁用：使用灰色
        - 按下：颜色加深 15%
        - 悬停：颜色变亮 10%
        - 选中：使用主题色
        """

        if not self.isEnabled():
            return {
                'text': theme_manager.semantic_qcolor("text.disabled"),
                'border': theme_manager.semantic_qcolor("text.disabled"),
                'bg': theme_manager.semantic_color('bg.canvas', theme_manager.color("bg.canvas")),
                'check': theme_manager.color("text.inverse") if self.isChecked() else None
            }

        base_color = QColor(self._color)
        if self._is_pressed:
            display_color = base_color.darker(115).name()
        elif self._is_hover:
            display_color = base_color.lighter(110).name()
        else:
            display_color = self._color

        if self.isChecked():
            return {
                'text': theme_manager.semantic_qcolor("text.primary"),
                'border': display_color,
                'bg': display_color,
                'check': theme_manager.color("text.inverse")
            }

        return {
            'text': display_color if self._is_hover else theme_manager.semantic_qcolor("text.primary"),
            'border': theme_manager.semantic_qcolor("text.primary"),
            'bg': theme_manager.color("bg.surface"),
            'check': None
        }

    def _get_text_margins(self, config):
        """计算文本边距"""
        box_margin = 3
        text_spacing = 6
        right_margin = 3
        text_left = box_margin + config['box_size'] + text_spacing
        return box_margin, text_left, right_margin

    def enterEvent(self, e):
        """鼠标进入事件"""
        if not self._is_hover:
            self._is_hover = True
            self._schedule_update()

    def leaveEvent(self, e):
        """鼠标离开事件"""
        if self._is_hover:
            self._is_hover = False
            self._schedule_update()

    def mousePressEvent(self, e):
        """鼠标按下事件"""
        if e.button() == Qt.LeftButton:
            self._is_pressed = True
            self._schedule_update()

    def mouseReleaseEvent(self, e):
        """鼠标释放事件"""
        if e.button() == Qt.LeftButton:
            self._is_pressed = False
            if self.rect().contains(e.pos()):
                self.clicked.emit(not self.isChecked())
                self.setChecked(not self.isChecked())
            self._schedule_update()

    def paintEvent(self, e):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        colors = self._get_colors()
        config = self._get_size_config()
        box_margin, text_left, _ = self._get_text_margins(config)
        dpr = self.devicePixelRatioF()

        # 绘制文本
        painter.setFont(self.font())
        painter.setPen(QColor(colors['text']))
        painter.drawText(
            QRectF(text_left, 0, self.width() - text_left, self.height()),
            Qt.AlignLeft | Qt.AlignVCenter,
            self.text()
        )

        # 直接绘制复选框，避免 pixmap 在分数 DPR 下裁切/缩放
        box_size = float(config['box_size'])
        box = snap_rect(QRectF(
            float(box_margin),
            (self.height() - box_size) / 2.0,
            box_size,
            box_size,
        ), dpr)
        radius = 3.0
        border_width = snap_width(float(config.get('border_width', 1.5)), dpr)

        if self.isChecked():
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(colors['bg']))
            painter.drawRoundedRect(box, radius, radius)

            if colors['check']:
                check_pen = QPen(QColor(colors['check']))
                # 对勾线宽与边框保持一致
                check_pen.setWidthF(border_width)
                check_pen.setCapStyle(Qt.RoundCap)
                check_pen.setJoinStyle(Qt.RoundJoin)
                painter.setPen(check_pen)

                path = QPainterPath()
                w, h = box.width(), box.height()
                lx, ly = box.left(), box.top()
                path.moveTo(lx + w * 0.24, ly + h * 0.5)
                path.lineTo(lx + w * 0.44, ly + h * 0.68)
                path.lineTo(lx + w * 0.74, ly + h * 0.32)
                painter.drawPath(path)
        else:
            # 用填充环绘制边框，避免描边在圆角处的 AA 厚度差异
            outer = QPainterPath()
            outer.addRoundedRect(box, radius, radius)
            inner = QPainterPath()
            inner.addRoundedRect(
                box.adjusted(border_width, border_width, -border_width, -border_width),
                max(0.0, radius - border_width),
                max(0.0, radius - border_width),
            )
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(colors['border']))
            painter.fillPath(outer.subtracted(inner), QColor(colors['border']))

    def sizeHint(self):
        """返回建议的尺寸"""
        config = self._get_size_config()
        if not config:
            return QSize(100, 32)

        box_margin, text_left, right_margin = self._get_text_margins(config)

        fm = self.fontMetrics()
        text_width = fm.horizontalAdvance(self.text())
        total_width = text_left + text_width + right_margin

        return QSize(total_width, config['height'])

    def _on_theme_changed(self, theme_name):
        """处理主题变化事件"""
        self._color = _parse_color(self._color_name)
        self._update_size()
        self.update()
