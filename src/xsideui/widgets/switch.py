"""Switch Component 开关组件

支持多种尺寸和颜色，自动适配主题切换。
"""
from typing import Union
from ..utils.qt_compat import QColor, QPainter, QAbstractButton, QWidget, QHBoxLayout, Qt, Signal, Property, \
    QPropertyAnimation, QEasingCurve, QTimer, QRectF
from ..utils.border import snap_rect

from .label import XLabel
from ..theme import theme_manager
from ..xenum import XColor, XSize

# 常量
THUMB_COLOR_ENABLED = "#f5f5f5"
ANIMATION_DURATION = 200
PADDING = 3
TRACK_MARGIN = 3
UPDATE_INTERVAL = 16  # ~60fps


def _parse_enum_value(value, enum_class):
    """解析枚举值"""
    return value.value if isinstance(value, enum_class) else value


def _parse_color(color):
    """解析颜色"""
    if not color:
        return theme_manager.colors.primary

    if isinstance(color, XColor):
        color = color.value

    colors = theme_manager.colors
    color_map = {
        'primary': colors.primary,
        'secondary': colors.secondary,
        'tertiary': colors.tertiary,
        'success': colors.success,
        'warning': colors.warning,
        'danger': colors.danger,
    }

    return color_map.get(color.lower(), color)


class OnlySwitch(QAbstractButton):
    """内部开关组件"""

    def __init__(self, checked=False, color=XColor.PRIMARY, size=XSize.DEFAULT, parent=None):
        super().__init__(parent)
        self.setObjectName("onlyswitch")
        self.setAttribute(Qt.WA_StyledBackground, True)

        self._color_name = color
        self._color = _parse_color(color)
        self._size = _parse_enum_value(size, XSize)

        self._handle_position = 1.0 if checked else 0.0
        self._thumb_scale = 1.0

        # 节流定时器，减少频繁重绘
        self._update_timer = QTimer(self)
        self._update_timer.setSingleShot(True)
        self._update_timer.setInterval(UPDATE_INTERVAL)
        self._update_timer.timeout.connect(self.update)

        self._update_size()
        self._setup_animations()

        self.setCheckable(True)
        self.setChecked(checked)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _setup_animations(self):
        """初始化动画"""
        self._handle_anim = QPropertyAnimation(self, b"handle_position", self)
        self._handle_anim.setDuration(ANIMATION_DURATION)
        self._handle_anim.setEasingCurve(QEasingCurve.InOutCubic)

    def _update_size(self):
        """更新尺寸"""
        config = self._get_config()
        if config:
            self.setFixedSize(config["width"], config["height"])

    def _get_config(self):
        """获取当前尺寸配置"""
        return theme_manager.switch.get(self._size)

    def setChecked(self, checked: bool):
        # 1. 调用父类原始方法，确保逻辑状态改变
        super().setChecked(checked)

        # 2. 同步更新动画位置属性
        # 如果当前没有动画在跑（比如界面初始化或外部直接设置），直接跳到目标点
        if not self._handle_anim.state() == QPropertyAnimation.Running:
            self._handle_position = 1.0 if checked else 0.0
            self.update()
        else:
            # 如果正在动画中，则让动画飞向新目标
            self._handle_anim.stop()
            self._handle_anim.setEndValue(1.0 if checked else 0.0)
            self._handle_anim.start()

    def set_size(self, size):
        """设置尺寸"""
        size = _parse_enum_value(size, XSize)
        if size in theme_manager.switch:
            self._size = size
            self._update_size()
            self._schedule_update()
            self.updateGeometry()
        return self

    def set_color(self, color):
        """设置开关颜色"""
        self._color_name = color
        self._color = _parse_color(color)
        self._schedule_update()
        return self

    @Property(float)
    def handle_position(self) -> float:
        return self._handle_position

    @handle_position.setter
    def handle_position(self, pos: float):
        self._handle_position = pos
        self.update()

    def _schedule_update(self):
        """调度更新（节流）"""
        self._update_timer.start()

    def _update_thumb_scale(self, scale):
        """更新滑块缩放"""
        if self._thumb_scale != scale:
            self._thumb_scale = scale
            self._schedule_update()

    def enterEvent(self, event):
        """鼠标进入事件"""
        if self.isEnabled():
            self.setCursor(Qt.PointingHandCursor)
            self._update_thumb_scale(1.1)

    def leaveEvent(self, event):
        """鼠标离开事件"""
        self._update_thumb_scale(1.0)

    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            self._update_thumb_scale(0.9)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self._update_thumb_scale(1.1 if self.underMouse() else 1.0)
        super().mouseReleaseEvent(event)

    def nextCheckState(self):
        """切换状态"""
        super().nextCheckState()
        checked = self.isChecked()
        self._handle_anim.setStartValue(self._handle_position)
        self._handle_anim.setEndValue(1.0 if checked else 0.0)
        self._handle_anim.start()

    def _get_colors(self):
        """获取当前状态的颜色"""
        colors = theme_manager.colors

        if not self.isEnabled():
            return {'track': colors.fill, 'thumb': colors.text_1}

        return {
            'track': self._color if self.isChecked() else colors.fill,
            'thumb': THUMB_COLOR_ENABLED if self.isChecked() else colors.text_1
        }

    def paintEvent(self, event):
        """绘制事件"""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        config = self._get_config()
        if not config:
            return

        colors = self._get_colors()
        dpr = self.devicePixelRatioF()

        # 直接绘制轨道，避免 pixmap 在分数 DPR 下裁切
        track_width = float(config["track_width"])
        track_height = float(config["height"])
        track_x = (self.width() - track_width) / 2.0
        track_rect = snap_rect(QRectF(track_x, 0.0, track_width, track_height), dpr)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(colors['track']))
        radius = track_height / 2.0
        p.drawRoundedRect(track_rect, radius, radius)

        # 直接绘制滑块（浮点尺寸/位置，hover 缩放也平滑）
        thumb_size = (track_height - TRACK_MARGIN * 2) * self._thumb_scale
        max_thumb_x = track_width - thumb_size - PADDING * 2
        thumb_x = track_x + PADDING + max_thumb_x * self._handle_position
        thumb_y = (self.height() - thumb_size) / 2.0
        thumb_rect = snap_rect(QRectF(thumb_x, thumb_y, thumb_size, thumb_size), dpr)

        p.setBrush(QColor(colors['thumb']))
        p.drawEllipse(thumb_rect)

    def _on_theme_changed(self):
        """处理主题变化事件"""
        self._color = _parse_color(self._color_name)
        self._update_size()
        self.update()


class XSwitch(QWidget):
    """切换组件"""

    clicked = Signal(bool)

    def __init__(
            self,
            text_on: str = "On",
            text_off: str = "Off",
            checked: bool = False,
            color: Union[XColor, str] = XColor.PRIMARY,
            size: XSize = XSize.DEFAULT,
            text_position: str = "right",  # 新增：支持 "left" 或 "right"
            parent=None
    ):
        """初始化切换组件。

            Args:
                text_on: 开启状态下的辅助描述（通常用于 Tooltip 或内部绘制）。
                text_off: 关闭状态下的辅助描述。
                checked: 初始开关状态。
                color: 开启状态下的轨道背景颜色。
                size: 组件尺寸规格。影响开关的高度、宽度以及滑块的直径。
                text_position: 文字的位置，left / right
                parent: 父级组件。
            """
        super().__init__(parent)
        self.setObjectName("xswitch")
        self.setAttribute(Qt.WA_StyledBackground, True)

        self._text_on_key = text_on
        self._text_off_key = text_off
        self._text_position = text_position.lower()
        self._size = _parse_enum_value(size, XSize)

        # 初始化内部组件
        self.switch = OnlySwitch(checked=checked, color=color, size=size)
        current_key = self._text_on_key if checked else self._text_off_key
        self.label = XLabel(current_key)

        # 布局处理
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(8)

        # 根据位置参数决定添加顺序
        self._setup_layout()
        self._update_size()

        # XLabel 自身会在 LanguageChange 时重译当前 On/Off 文案，
        # 这里不再连接 XI18N 单例信号，避免控件销毁时残留跨对象连接。
        self.switch.clicked.connect(self._on_switch_clicked)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _update_size(self):
        """同步行高、标签字体，并让轨道在行内垂直居中"""
        config = theme_manager.switch.get(self._size)
        if not config:
            return

        row_height = int(config.get("row_height", config["height"]))
        font_size = int(config.get("font_size", 14))

        self.setFixedHeight(row_height)
        self.label.set_font_size(font_size)
        self.label.set_weight(500)
        self.label.set_color(
            theme_manager.colors.text_1 if self.isEnabled() else theme_manager.colors.text_disabled
        )
        self.main_layout.setAlignment(self.switch, Qt.AlignVCenter)
        self.main_layout.setAlignment(self.label, Qt.AlignVCenter)
        self.updateGeometry()

    def _setup_layout(self):
        """根据文字位置配置布局顺序"""
        # 先清空布局（用于可能的动态切换位置）
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            if item.widget():
                item.widget().hide()

        if self._text_position == "left":
            # 文字在左：Label -> Switch
            self.main_layout.addWidget(self.label, 0, Qt.AlignVCenter)
            self.main_layout.addWidget(self.switch, 0, Qt.AlignVCenter)
            # 文字右对齐，靠近开关
            self.label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        else:
            # 文字在右：Switch -> Label (默认)
            self.main_layout.addWidget(self.switch, 0, Qt.AlignVCenter)
            self.main_layout.addWidget(self.label, 0, Qt.AlignVCenter)
            # 文字左对齐
            self.label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        self.label.show()
        self.switch.show()

    def _update_label_text(self):
        """
        同步逻辑：根据 Check 状态决定 Label 应该持有的 Key
        """
        is_checked = self.switch.isChecked()
        target_key = self._text_on_key if is_checked else self._text_off_key

        self.label.setText(target_key)

    def _on_switch_clicked(self, checked):
        """处理开关点击事件"""
        self._update_label_text()
        self.clicked.emit(checked)

    def set_text_position(self, position: str):
        """动态设置文字位置"""
        if position.lower() in ["left", "right"]:
            self._text_position = position.lower()
            self._setup_layout()
        return self

    def setChecked(self, checked: bool):
        """设置开关状态"""
        if self.switch.isChecked() != checked:
            self.switch.setChecked(checked)
            # 必须调用这个，否则 XLabel 里的 key 永远是旧的
            self._update_label_text()
            self.switch.update()

    def set_checked(self, checked: bool):
        """设置开关状态（链式调用）"""
        self.setChecked(checked)
        return self

    def isChecked(self) -> bool:
        """获取开关状态"""
        return self.switch.isChecked()

    def setEnabled(self, enabled: bool):
        """设置开关启用/禁用状态"""
        super().setEnabled(enabled)
        self.switch.setEnabled(enabled)
        self.label.setEnabled(enabled)
        self._update_size()

    def set_size(self, size):
        """设置尺寸"""
        size = _parse_enum_value(size, XSize)
        if size in theme_manager.switch:
            self._size = size
            self.switch.set_size(size)
            self._update_size()
        return self

    def set_color(self, color):
        """设置开关颜色"""
        color = _parse_enum_value(color, XColor)
        self.switch.set_color(color)
        return self

    def _on_theme_changed(self, theme_name):
        """处理主题变化事件"""
        self.label.update()
        self._update_size()
