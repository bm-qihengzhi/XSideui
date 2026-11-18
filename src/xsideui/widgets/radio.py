"""Radio Button Component 单选按钮组件

支持多种尺寸和颜色，自动适配主题切换。
"""
from typing import Union

from ..utils.qt_compat import QColor, QPainter, QPainterPath, QFontMetrics, Qt, Signal, QRectF, QSize, \
    QTimer, QRadioButton, QEvent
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

    return color_map.get(str(color).lower(), color)


class XRadioButton(QRadioButton):
    """单选按钮组件"""

    clicked = Signal(bool)

    def __init__(
        self,
        text: str = "",
        checked: bool = False,
        size: XSize = XSize.DEFAULT,
        color:Union[XColor, str]=XColor.PRIMARY,
        parent=None
    ):
        """初始化单选按钮。

            Args:
                text: 按钮显示的标签文本。
                checked: 初始选中状态。
                size: 组件尺寸规格。影响圆圈大小和字体间距。
                color: 选中态的主题颜色。支持 XColor 枚举或十六进制字符串。
                parent: 父级组件。
            """
        super().__init__(text, parent)
        self.setObjectName("xradio")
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

        # 初始化国际化
        self.retranslateUi()

        self._update_size()
        theme_manager.theme_changed.connect(self._on_theme_changed)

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
        return theme_manager.radio.get(self._size)

    def _schedule_update(self):
        """调度更新（节流）"""
        self._update_timer.start()

    def set_size(self, size):
        """设置单选按钮尺寸"""
        size = _parse_enum_value(size, XSize)
        if size in theme_manager.radio:
            self._size = size
            self._update_size()
            self._schedule_update()
            self.updateGeometry()
        return self

    def set_color(self, color):
        """设置单选按钮颜色"""
        self._color_name = color
        self._color = _parse_color(color)
        self._schedule_update()
        return self


    def retranslateUi(self):
        """当语言切换或文本更新时调用"""
        if not self._text_key:
            super().setText("")
            return
        translated = XI18N.x_tr(self._text_key)
        super().setText(translated)
        self.updateGeometry()
        self.update()

    def changeEvent(self, event):
        """监听国际化事件"""
        if event.type() == QEvent.LanguageChange:
            self.retranslateUi()
        super().changeEvent(event)

    def setText(self, text: str):
        """重写 setText，确保外部修改文本时同步更新翻译键"""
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
                'dot': theme_manager.semantic_qcolor("text.disabled") if self.isChecked() else None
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
                'text': display_color,
                'border': display_color,
                'dot': display_color
            }

        if self._is_hover:
            return {
                'text': display_color,
                'border': theme_manager.semantic_qcolor("text.primary"),
                'dot': None
            }

        return {
            'text': theme_manager.semantic_qcolor("text.primary"),
            'border': theme_manager.semantic_qcolor("text.primary"),
            'dot': None
        }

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
                self.setChecked(True)
                self.clicked.emit(True)
            self._schedule_update()

    def paintEvent(self, e):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        colors = self._get_colors()
        config = self._get_size_config()
        dpr = self.devicePixelRatioF()

        # 计算文本位置
        margin, spacing = 4, 8
        diameter = float(config['radius']) * 2.0
        text_left = margin + diameter + spacing

        # 绘制文本
        painter.setFont(self.font())
        painter.setPen(QColor(colors['text']))
        painter.drawText(
            QRectF(text_left, 0, self.width() - text_left, self.height()),
            Qt.AlignLeft | Qt.AlignVCenter,
            self.text()
        )

        # 直接绘制单选圆环与内点，避免 pixmap 在分数 DPR 下裁切
        box = snap_rect(QRectF(
            float(margin),
            (self.height() - diameter) / 2.0,
            diameter,
            diameter,
        ), dpr)
        center = box.center()

        # 用填充环绘制圆环，避免描边在圆角处的 AA 厚度差异
        border_width = snap_width(float(config.get('border_width', 2)), dpr)
        outer = QPainterPath()
        outer.addEllipse(box)
        inner = QPainterPath()
        inner.addEllipse(
            box.adjusted(border_width, border_width, -border_width, -border_width)
        )
        painter.setPen(Qt.NoPen)
        painter.fillPath(outer.subtracted(inner), QColor(colors['border']))

        if self.isChecked() and colors['dot']:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(colors['dot']))
            dot_radius = float(config.get('inner_radius', config['radius'] * 0.5))
            if self._is_pressed:
                dot_radius *= 0.85
            painter.drawEllipse(center, dot_radius, dot_radius)

    def sizeHint(self):
        """返回建议的尺寸"""
        config = self._get_size_config()
        if not config:
            return QSize(100, 32)

        fm = QFontMetrics(self.font())
        w = 4 + (config['radius'] * 2) + 8 + fm.horizontalAdvance(self.text()) + 6

        return QSize(w, config['height'])

    def _on_theme_changed(self, theme_name):
        """处理主题变化事件"""
        self._color = _parse_color(self._color_name)
        self._update_size()
        self.update()
