"""Optimized theme management for XmSideUI
XmSideUI 优化后的主题管理模块

This module provides optimized theme management functionality:
本模块提供优化的主题管理功能：

1. Fast startup - only load current theme styles
   快速启动 - 只加载当前主题样式
2. Fast switching - use global stylesheet + async preload
   快速切换 - 使用全局样式表 + 异步预加载
3. High efficiency - smart caching + batch updates
   高效运行 - 智能缓存 + 批量更新
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional

from .. import _resources
from ..utils.qt_compat import QFont, QObject, QSettings, QThread, Signal, QApplication, QWidget, QLabel, \
    QPropertyAnimation, QEasingCurve, QPainter, QPainterPath, QPolygon, \
    QPoint, Qt, Property, QLinearGradient, QColor, get_font_families
from .qss_loader import qss_loader
from .thmem_config import ThemeConfig
from .theme_types import ThemeType
from .palette import build_palettes


@lru_cache(maxsize=2048)
def _parse_qcolor_tuple(text: str):
    """把颜色文本解析为 (r, g, b, a) 并缓存，避免绘制/切换期间反复正则解析。"""
    match = re.match(
        r"rgba?\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)"
        r"(?:\s*,\s*([0-9.]+)\s*)?\)",
        text,
        re.IGNORECASE,
    )
    if match:
        r, g, b = (max(0, min(255, int(round(float(match.group(i)))))) for i in (1, 2, 3))
        alpha = 1.0 if match.group(4) is None else max(0.0, min(1.0, float(match.group(4))))
        return (r, g, b, int(round(alpha * 255)))
    color = QColor(text)
    if color.isValid():
        return (color.red(), color.green(), color.blue(), color.alpha())
    return None


class ThemeRegistry:
    """主题注册表

    管理所有可用的主题配置
    """

    def __init__(self):
        self._themes: Dict[str, ThemeConfig] = {}
        self._load_builtin_themes()

    def _load_builtin_themes(self):
        """加载内置主题"""
        try:
            light_config = json.loads(
                _resources.read_text('theme/color_json/light.json'))
            dark_config = json.loads(
                _resources.read_text('theme/color_json/dark.json'))

            self.register_theme(
                ThemeConfig(
                    name="light",
                    display_name=light_config.get("display_name", "Light Theme"),
                    seed=light_config.get("seed", {}),
                    theme_type=ThemeType.LIGHT,
                    fonts=light_config.get("fonts", {}),
                    spacing=light_config.get("spacing", {}),
                    height=light_config.get("height", {}),
                    border_radius=light_config.get("border_radius", {}),
                    border_width=light_config.get("border_width", {}),
                    opacity=light_config.get("opacity", {}),
                    shadow=light_config.get("shadow", {}),
                    radio=light_config.get("radio", {}),
                    checkbox=light_config.get("checkbox", {}),
                    switch=light_config.get("switch", {}),
                    palette=light_config.get("palette", {}),
                    semantic=light_config.get("semantic", {}),
                    components=light_config.get("components", {})
                )
            )

            self.register_theme(
                ThemeConfig(
                    name="dark",
                    display_name=dark_config.get("display_name", "Dark Theme"),
                    seed=dark_config.get("seed", {}),
                    theme_type=ThemeType.DARK,
                    fonts=dark_config.get("fonts", {}),
                    spacing=dark_config.get("spacing", {}),
                    height=dark_config.get("height", {}),
                    border_radius=dark_config.get("border_radius", {}),
                    border_width=dark_config.get("border_width", {}),
                    opacity=dark_config.get("opacity", {}),
                    shadow=dark_config.get("shadow", {}),
                    radio=dark_config.get("radio", {}),
                    checkbox=dark_config.get("checkbox", {}),
                    switch=dark_config.get("switch", {}),
                    palette=dark_config.get("palette", {}),
                    semantic=dark_config.get("semantic", {}),
                    components=dark_config.get("components", {})
                )
            )
        except Exception as e:
            print(f"Warning: Failed to load builtin color_json: {e}")

    def register_theme(self, theme_config: ThemeConfig):
        """注册主题

        Args:
            theme_config: 主题配置
        """
        self._themes[theme_config.name] = theme_config

    def get_theme(self, name: str) -> Optional[ThemeConfig]:
        """获取主题配置

        Args:
            name: 主题名称

        Returns:
            主题配置，如果不存在则返回 None
        """
        return self._themes.get(name)

    def list_themes(self):
        """列出所有主题

        Returns:
            主题配置列表
        """
        return list(self._themes.values())

    def has_theme(self, name: str) -> bool:
        """检查主题是否存在

        Args:
            name: 主题名称

        Returns:
            如果主题存在返回 True，否则返回 False
        """
        return name in self._themes

    def unregister_theme(self, name: str):
        """注销主题

        Args:
            name: 主题名称
        """
        if name in self._themes:
            del self._themes[name]


class ThemePreloadThread(QThread):
    """主题预加载线程
    
    在后台预加载主题样式，避免阻塞主线程
    """
    preload_finished = Signal(str)
    preload_failed = Signal(str, str)

    def __init__(self, theme_name: str, theme_config: ThemeConfig, button_combos=None):
        super().__init__()
        self._theme_name = theme_name
        self._theme_config = theme_config
        self._button_combos = button_combos
        self._should_stop = False

    def stop(self):
        """安全停止线程"""
        self._should_stop = True
        self.wait(1000)  # 等待最多 1 秒

    def run(self):
        """在后台线程中预加载样式"""
        try:
            # 预加载 QSS 文件
            qss_loader.load_theme_stylesheet(self._theme_config, self._button_combos)

            if not self._should_stop:
                self.preload_finished.emit(self._theme_name)
        except Exception as e:
            print(f"[预加载] 预加载失败: {e}")
            self.preload_failed.emit(self._theme_name, str(e))


class ThemeTransitioner(QLabel):
    """主题切换过渡遮罩 - 横向对角扫掠版 (Diagonal Wipe)"""

    def __init__(self, target_widget: QWidget, duration=600, auto_start=True):
        super().__init__(target_widget)
        # 1. 捕获旧外观
        self._pixmap = target_widget.grab()
        self._new_pixmap = None
        self._glow_color = QColor(theme_manager.color("text.inverse", "#ffffff"))
        self._glow_color.setAlpha(60)
        self.setGeometry(target_widget.rect())
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        # 不透明覆盖层：动画期间不再让 Qt 逐帧重绘底下的整个窗口树
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)

        # 2. 动画属性
        self._progress = 0.0
        self._started = False
        self.ani = QPropertyAnimation(self, b"progress")
        self.ani.setDuration(duration)
        self.ani.setStartValue(0.0)
        self.ani.setEndValue(1.0)
        self.ani.setEasingCurve(QEasingCurve.InOutQuart)  # 对角线路径长，用 InOut 曲线更顺滑
        self.ani.finished.connect(self.deleteLater)

        self.show()
        if auto_start:
            self.start()

    def capture_new_pixmap(self, target_widget: QWidget):
        """主题切换完成后捕获新外观，供不透明遮罩做双图扫掠。"""
        was_visible = self.isVisible()
        if was_visible:
            self.hide()
        try:
            self._new_pixmap = target_widget.grab()
            glow = QColor(theme_manager.color("text.inverse", "#ffffff"))
            glow.setAlpha(60)
            self._glow_color = glow
        finally:
            if was_visible:
                self.show()
                self.raise_()
        self.update()

    def start(self):
        if self._started:
            return
        self._started = True
        self.ani.start()

    @Property(float)
    def progress(self):
        return self._progress

    @progress.setter
    def progress(self, value):
        self._progress = value
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        # pixmap 与窗口像素 1:1，无需 SmoothPixmapTransform（避免逐帧重采样）
        new_pixmap = self._new_pixmap
        if new_pixmap is None:
            # 新图尚未捕获（主题切换进行中）：先整窗显示旧图
            painter.setCompositionMode(QPainter.CompositionMode_Source)
            painter.drawPixmap(0, 0, self._pixmap)
            return

        # Source 模式保留半透明窗口圆角/阴影的 alpha 通道
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.drawPixmap(0, 0, new_pixmap)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        w, h = self.width(), self.height()
        total_len = (w + h)
        current_x = total_len * self._progress

        # 1. 在裁剪区域内覆盖旧图（不透明遮罩，底层窗口无需逐帧重绘）
        painter.save()
        painter.setClipPath(self._create_wipe_path(w, h, current_x))
        painter.drawPixmap(0, 0, self._pixmap)
        painter.restore()

        # 2. 扫掠光带
        glow_width = 60
        gradient = QLinearGradient(current_x - glow_width, 0, current_x, glow_width)
        gradient.setColorAt(0, Qt.transparent)
        gradient.setColorAt(0.5, self._glow_color)
        gradient.setColorAt(1, Qt.transparent)

        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        glow_polygon = QPolygon([
            QPoint(int(current_x), 0),
            QPoint(int(current_x - glow_width), 0),
            QPoint(0, int(current_x - glow_width)),
            QPoint(0, int(current_x))
        ])
        painter.setOpacity(1.0 - (self._progress * 0.5))
        painter.drawPolygon(glow_polygon)


    def _create_wipe_path(self, w, h, offset):
        # 构建一个简单的三角形/四边形用于裁剪
        path = QPainterPath()
        polygon = QPolygon([
            QPoint(int(offset), 0),
            QPoint(w, 0),
            QPoint(w, h),
            QPoint(0, h),
            QPoint(0, int(offset))
        ])
        path.addPolygon(polygon)
        return path


class Theme(QObject):
    """优化后的主题管理器单例类
    
    优化策略：
    1. 快速启动 - 只加载当前主题的样式
    2. 快速切换 - 立即应用全局样式表 + 后台预加载
    3. 高效运行 - 智能缓存 + 批量更新
    
    Examples:
        # Switch theme mode 切换主题模式
        theme_manager.set_theme("dark")
        
        # Toggle between light/dark 明暗主题切换
        theme_manager.toggle_theme()
        
        # Set theme colors 设置主题色
        theme_manager.set_primary_color("#FF0000")
    """

    theme_changed = Signal(str)
    theme_changing = Signal(str)
    theme_preloaded = Signal(str)
    _instance = None

    def __new__(cls):
        """Ensure singleton pattern
        确保单例模式
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize theme manager
        初始化主题管理器
        """
        if not hasattr(self, 'initialized'):
            super().__init__()
            self._settings = QSettings('XmSideUI', 'Theme')

            self._registry = ThemeRegistry()

            saved_theme_name = self._settings.value('theme_name', 'light')
            self._current_theme = self._get_theme_or_default(saved_theme_name)

            self._custom_primary_colors: Dict[str, str] = {}
            self._preload_thread = None
            self._preloaded_themes = set()
            self._stylesheet_applied = False  # 标记是否已应用样式表
            self._font_cache = {}  # 字体缓存
            self._theme_revision = 0
            # 主题切换扫掠动画：可整体关闭 / 限制控件数与窗口设备像素面积
            self.animation_enabled = True
            self.animation_widget_limit = 200
            self.animation_max_pixels = 8_000_000

            # 按钮 (variant, color) 使用集合：QSS 只生成实际用到的组合规则
            self._button_style_combos = {
                (variant, "primary")
                for variant in ("solid", "outlined", "filled", "text", "link")
            }
            self._button_style_dirty = False
            self._stylesheet_generated = False


            # 启动时只加载当前主题的样式（快速启动）
            self._preload_current_theme()

            self.initialized = True

    def initialize(self):
        """初始化主题系统（自动调用，无需手动调用）
        
        内部自动调用，用户无需关心
        """
        if not self._stylesheet_applied:
            self._apply_global_stylesheet()
            self._stylesheet_applied = True
            print(f"[主题] 主题系统初始化完成")
        self._preload_available_themes()

    def _ensure_initialized(self):
        """确保主题系统已初始化（内部方法）"""
        if not self._stylesheet_applied:
            self.initialize()

    def _get_theme_or_default(self, theme_name: str) -> ThemeConfig:
        """获取主题配置，如果不存在则返回默认主题"""
        theme = self._registry.get_theme(theme_name)
        if theme is None:
            theme = self._registry.get_theme("light")
        return theme

    def _preload_current_theme(self):
        """预加载当前主题的样式（启动时调用）"""
        # 预加载 QSS 文件
        qss_loader.load_theme_stylesheet(
            self._current_theme, frozenset(self._button_style_combos)
        )
        self._preloaded_themes.add(self._current_theme.name)

        # 尝试应用全局样式表（如果 QApplication 已创建）
        self._apply_global_stylesheet_if_ready()

    def _apply_global_stylesheet_if_ready(self):
        """如果 QApplication 已创建，则应用全局样式表"""
        app = QApplication.instance()
        if app is not None:
            self._apply_global_stylesheet()
            self._stylesheet_applied = True

    def _preload_available_themes(self):
        for theme in self._registry.list_themes():
            if theme.name in self._preloaded_themes:
                continue
            try:
                qss_loader.load_theme_stylesheet(
                    theme, frozenset(self._button_style_combos)
                )
                self._preloaded_themes.add(theme.name)
            except Exception:
                pass

    def _preload_theme_async(self, theme_name: str, theme_config: ThemeConfig):
        """异步预加载主题样式（切换主题时调用）"""
        if theme_name in self._preloaded_themes:
            return

        if self._preload_thread and self._preload_thread.isRunning():
            return

        # 创建新的预加载线程
        self._preload_thread = ThemePreloadThread(
            theme_name, theme_config, frozenset(self._button_style_combos)
        )
        self._preload_thread.preload_finished.connect(self._on_preload_finished)
        self._preload_thread.preload_failed.connect(self._on_preload_failed)
        self._preload_thread.start()

    def _on_preload_finished(self, theme_name: str):
        """预加载完成回调"""
        self._preloaded_themes.add(theme_name)
        self.theme_preloaded.emit(theme_name)
        print(f"[预加载] 主题 {theme_name} 预加载完成")

    def _on_preload_failed(self, theme_name: str, error: str):
        """预加载失败回调"""
        print(f"[预加载] 主题 {theme_name} 预加载失败: {error}")

    def get_font(self, size_key="size_m", weight_key="weight_regular") -> QFont:
        """获取字体（带缓存和跨平台支持）

        Args:
            size_key: 字体尺寸键（如 "size_s", "size_m", "size_l"）
            weight_key: 字体权重键（如 "weight_regular", "weight_medium", "weight_bold"）

        Returns:
            QFont: 字体对象
        """
        # 生成缓存键
        cache_key = (size_key, weight_key)
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]

        # 获取尺寸
        size_str = self.fonts.get(size_key, "14px")
        pixel_size = int(str(size_str).replace("px", ""))

        font = self._build_font(pixel_size, weight_key)
        self._font_cache[cache_key] = font
        return font

    def get_font_px(self, pixel_size: int, weight_key="weight_regular") -> QFont:
        """按显式逻辑像素创建字体（用于各组件配置中的 font_size）"""
        pixel_size = int(pixel_size)
        cache_key = ("px", pixel_size, weight_key)
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]

        font = self._build_font(pixel_size, weight_key)
        self._font_cache[cache_key] = font
        return font

    def get_font_px_for_weight(self, pixel_size: int, css_weight: int) -> QFont:
        """按 CSS 字重构建像素字体，复用已校验的字体族。"""
        pixel_size = int(pixel_size)
        css_weight = int(css_weight)
        cache_key = ("pxw", pixel_size, css_weight)
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]

        font = self._build_font_from_css_weight(pixel_size, css_weight)
        self._font_cache[cache_key] = font
        return font

    def _build_font(self, pixel_size: int, weight_key: str) -> QFont:
        """构建字体（校验字体族、映射权重）"""
        fonts_cfg = self.fonts

        css_weight = int(fonts_cfg.get(weight_key, "400"))
        return self._build_font_from_css_weight(pixel_size, css_weight)

    def _build_font_from_css_weight(self, pixel_size: int, css_weight: int) -> QFont:
        """用已验证字体族和 CSS 字重构建 QFont。"""
        fonts_cfg = self.fonts
        family_str = fonts_cfg.get("family", "")
        if not family_str:
            families = self._get_default_font_families()
        else:
            families = [f.strip().strip('"') for f in family_str.split(',')]

        available_families = get_font_families()
        valid_families = [f for f in families if f in available_families]
        if not valid_families:
            valid_families = ["sans-serif"]

        qt_weight = self._css_weight_to_qt_weight(int(css_weight))
        font = QFont()
        font.setFamilies(valid_families)
        font.setPixelSize(int(pixel_size))
        font.setWeight(qt_weight)
        font.setStyleStrategy(QFont.PreferAntialias)
        return font

    def _css_weight_to_qt_weight(self, css_weight: int) -> int:
        """将 CSS 字体权重转换为 Qt 字体权重

        Args:
            css_weight: CSS 字体权重（100-900）

        Returns:
            Qt 字体权重（0-99）
        """
        if css_weight <= 400:
            return QFont.Normal  # 50
        elif css_weight <= 500:
            return QFont.Medium  # 57
        elif css_weight <= 600:
            return QFont.DemiBold  # 63
        else:
            return QFont.Bold  # 75

    def _get_default_font_families(self) -> list:
        """获取跨平台默认字体族列表

        Returns:
            字体族列表，按优先级排序
        """
        import sys
        platform = sys.platform

        # 跨平台默认字体配置
        default_families = {
            'win32': ['Microsoft YaHei UI', 'Microsoft YaHei', 'SimHei'],
            'darwin': ['PingFang SC', 'STHeiti', 'Helvetica'],
            'linux': ['Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'WenQuanYi Zen Hei']
        }

        return default_families.get(platform, ['sans-serif'])

    @property
    def seed(self) -> Dict[str, str]:
        """当前主题的基础 seed 色。"""
        return getattr(self._current_theme, "seed", {}) or {}

    def color(self, name: str, default: str = None) -> str:
        """按语义 token 或 seed 名读取颜色。"""
        return self._current_theme.color(name, default)

    def seed_color(self, name: str, default: str = None) -> str:
        """按 seed 名读取基础色。"""
        return self._current_theme.seed_color(name, default)

    @property
    def palette(self) -> Dict[str, list]:
        """当前主题的色板。"""
        return getattr(self._current_theme, "palette", {}) or {}

    @property
    def semantic(self) -> Dict[str, str]:
        """当前主题的语义色。"""
        return getattr(self._current_theme, "semantic", {}) or {}

    @property
    def components(self) -> Dict[str, dict]:
        """当前主题的组件 token。"""
        return getattr(self._current_theme, "components", {}) or {}

    @staticmethod
    def _token_key(name) -> str:
        return ThemeConfig._token_key(name)

    def semantic_color(self, name: str, default: str = None) -> str:
        """按语义名读取颜色，兼容 dot / snake / camelCase。"""
        return self._current_theme.semantic_color(name, default)

    @staticmethod
    def _qcolor_from_text(value) -> QColor:
        if value is None:
            return None
        parsed = _parse_qcolor_tuple(str(value).strip())
        if parsed is None:
            return None
        return QColor(*parsed)

    def semantic_qcolor(self, name: str, default: str = None) -> QColor:
        """按语义名返回 QColor，支持 hex / rgb() / rgba()。"""
        value = self.semantic_color(name, default)
        color = self._qcolor_from_text(value)
        if color is None:
            color = self._qcolor_from_text(default)
        return color

    def color_qcolor(self, name: str, default: str = None) -> QColor:
        """按语义 token、seed 名或颜色字符串返回 QColor。"""
        if not name:
            return self._qcolor_from_text(default)
        aliases = {"secondary": "icon.secondary", "tertiary": "icon.tertiary"}
        mapped = aliases.get(str(name).lower(), name)
        value = self.semantic_color(mapped)
        if value is None:
            value = self.seed.get(mapped)
        if value is None:
            value = name
        color = self._qcolor_from_text(value)
        if color is None:
            color = self._qcolor_from_text(default)
        return color

    def component_token(self, component: str, name: str, default=None):
        """读取组件 token，例如 component_token("button", "height")。"""
        tokens = self.components.get(component) or {}
        if name in tokens:
            return tokens[name]
        key = self._token_key(name)
        for candidate, value in tokens.items():
            if self._token_key(candidate) == key:
                return value
        return default

    def palette_color(self, family: str, step: int, default: str = None) -> str:
        """读取 1-10 级色板颜色。"""
        colors = self.palette.get(family) or []
        index = int(step) - 1
        if 0 <= index < len(colors):
            return colors[index]
        return default

    @property
    def is_dark(self) -> bool:
        """Check if current theme is dark
        检查当前是否为暗色主题
        """
        return self._current_theme.theme_type == ThemeType.DARK

    @property
    def theme_name(self) -> str:
        """Get current theme name
        获取当前主题名称
        """
        return self._current_theme.name

    @property
    def theme_revision(self) -> int:
        """当前主题版本号，每次主题或主题色变化时递增"""
        return self._theme_revision

    @property
    def theme_type(self) -> ThemeType:
        """Get current theme type
        获取当前主题类型
        """
        return self._current_theme.theme_type

    @property
    def registry(self) -> ThemeRegistry:
        """Get theme registry
        获取主题注册表
        """
        return self._registry

    @property
    def fonts(self) -> Dict[str, str]:
        """Get current theme fonts
        获取当前主题字体配置
        """
        return self._current_theme.fonts

    @property
    def spacing(self) -> Dict[str, str]:
        """Get current theme spacing
        获取当前主题间距配置
        """
        return self._current_theme.spacing

    @property
    def height(self) -> Dict[str, str]:
        """Get current theme height
        获取当前主题高度配置
        """
        return self._current_theme.height

    @property
    def border_radius(self) -> Dict[str, str]:
        """Get current theme border radius
        获取当前主题圆角配置
        """
        return self._current_theme.border_radius

    @property
    def radio(self) -> Dict[str, Dict[str, int]]:
        """Get current theme radio button config
        获取当前主题单选按钮配置
        """
        return self._current_theme.radio

    @property
    def checkbox(self) -> Dict[str, Dict[str, int]]:
        """Get current theme checkbox config
        获取当前主题复选框配置
        """
        return self._current_theme.checkbox

    @property
    def switch(self) -> Dict[str, Dict[str, int]]:
        """Get current theme switch config
        获取当前主题开关配置
        """
        return self._current_theme.switch

    def set_theme(self, theme_name: str, animate: bool = True):
        """设置主题（优化版）
        
        优化策略：
        1. 简单窗口保留扫掠动画，复杂窗口直接切换
        2. 批量关闭窗口更新后应用全局样式表和主题回调
        3. 预加载过的主题不再启动后台线程
        
        Args:
            theme_name: 主题名称
            
        Raises:
            ValueError: 如果主题不存在
        """
        theme = self._registry.get_theme(theme_name)
        if theme is None:
            raise ValueError(f"Theme '{theme_name}' not found")

        app = QApplication.instance()
        active_win = app.activeWindow() if app is not None else None
        use_animation = bool(
            animate and active_win is not None and self._should_animate(active_win)
        )

        transitioner = None
        if use_animation:
            transitioner = ThemeTransitioner(
                active_win, duration=450, auto_start=False
            )

        self.theme_changing.emit(theme_name)

        self._current_theme = theme
        if theme_name in self._custom_primary_colors:
            primary_color = self._custom_primary_colors[theme_name]
            self._current_theme = self._current_theme.with_primary_color(primary_color)
        self._theme_revision += 1

        self._settings.setValue('theme_name', theme_name)

        # 动画与否都先冻结可见顶层窗口的更新：setStyleSheet 与 theme_changed
        # 回调会产生大量 update()，统一在 finally 里合并为一次重绘
        update_targets = self._visible_update_targets()
        for widget in update_targets:
            widget.setUpdatesEnabled(False)

        try:
            self._apply_global_stylesheet()
            self._preload_theme_async(theme_name, self._current_theme)
            self.theme_changed.emit(theme_name)
        finally:
            for widget in update_targets:
                widget.setUpdatesEnabled(True)
                widget.update()

        if transitioner is not None:
            # 双图不透明遮罩：先捕获新主题外观，再启动扫掠
            transitioner.capture_new_pixmap(active_win)
            transitioner.start()

    def set_animation_enabled(self, enabled: bool):
        """开关主题切换扫掠动画（消费方可按需关闭，等价于直接赋值 animation_enabled）。"""
        self.animation_enabled = bool(enabled)

    def _should_animate(self, active_win: QWidget) -> bool:
        if not getattr(self, "animation_enabled", True):
            return False
        limit = getattr(self, "animation_widget_limit", 200)
        if limit <= 0:
            return False
        count = 1
        for widget in active_win.findChildren(QWidget):
            if widget.isVisible():
                count += 1
                if count > limit:
                    return False
        max_pixels = getattr(self, "animation_max_pixels", 8_000_000)
        if max_pixels and max_pixels > 0:
            dpr = active_win.devicePixelRatioF() or 1.0
            if (active_win.width() * dpr) * (active_win.height() * dpr) > max_pixels:
                return False
        return True

    def _visible_update_targets(self):
        app = QApplication.instance()
        if app is None:
            return []
        targets = []
        for widget in app.topLevelWidgets():
            if not widget.isVisible():
                continue
            flags = widget.windowFlags()
            if flags & (Qt.Popup | Qt.ToolTip):
                continue
            targets.append(widget)
        return targets

    def register_button_style(self, variant: str, color: str):
        """登记 XPushButton 实际使用的 (variant, color) 组合，供 QSS 裁剪规则。"""
        combo = (str(variant), str(color))
        if combo in self._button_style_combos:
            return
        self._button_style_combos.add(combo)
        if self._stylesheet_generated:
            self._button_style_dirty = True

    def flush_button_style_combos(self):
        """有新的按钮组合登记后，在下一次按钮显示前同步刷新一次样式表。"""
        if not self._button_style_dirty:
            return
        self._button_style_dirty = False
        if not self._stylesheet_generated:
            return
        app = QApplication.instance()
        if app is None:
            return
        self._apply_global_stylesheet()

    def _apply_global_stylesheet(self):
        """应用全局样式表
        
        生成并应用全局样式表，实现快速切换
        """

        # 加载 QSS 文件（按钮规则按实际使用组合裁剪）
        global_stylesheet = qss_loader.load_theme_stylesheet(
            self._current_theme, frozenset(self._button_style_combos)
        )
        self._stylesheet_generated = True
        self._button_style_dirty = False

        # 应用到整个应用
        QApplication.instance().setStyleSheet(global_stylesheet)

    def toggle_theme(self):
        """明暗切换主题（优化版）"""
        current_type = self._current_theme.theme_type
        new_type = ThemeType.DARK if current_type == ThemeType.LIGHT else ThemeType.LIGHT

        for theme in self._registry.list_themes():
            if theme.theme_type == new_type:
                self.set_theme(theme.name)
                return

    def set_primary_colors(self, color_map: Dict[str, str]):
        """一次性设置多种模式的主题色

        Args:
            color_map: 字典格式，例如 {"light": "#eb2f96", "dark": "#722ed1"}
        """
        if not isinstance(color_map, dict):
            print("[主题] 错误: 参数必须是一个字典，例如 {'light': '#color1', 'dark': '#color2'}")
            return

        changed_current = False

        for theme_name, primary_color in color_map.items():
            # 1. 记录到自定义颜色映射表中
            self._custom_primary_colors[theme_name] = primary_color

            # 2. 同步更新注册表中的配置对象
            theme_cfg = self._registry.get_theme(theme_name)
            if theme_cfg:
                new_cfg = theme_cfg.with_primary_color(primary_color)
                self._registry.register_theme(new_cfg)

                # 3. 如果修改的是当前正在激活的主题，标记需要更新 UI
                if theme_name == self._current_theme.name:
                    self._current_theme = new_cfg
                    changed_current = True
            else:
                print(f"[主题] 警告: 未找到名为 '{theme_name}' 的主题，已跳过颜色设置")

        # 4. 如果当前主题被修改了，统一触发一次 UI 更新
        if changed_current:
            self._theme_revision += 1
            self._apply_global_stylesheet_if_ready()
            self.theme_changed.emit(self._current_theme.name)

    def register_custom_theme(self, theme_config: ThemeConfig):
        """注册自定义主题。支持 ThemeConfig 或 seed 字典。"""
        if isinstance(theme_config, dict):
            theme_config = self._theme_from_mapping(theme_config)
        if theme_config is not None:
            self._registry.register_theme(theme_config)

    def _theme_from_mapping(self, config: Dict) -> Optional[ThemeConfig]:
        """�� seed/����ɫ���ֵ䴴�� ThemeConfig��"""
        try:
            name = str(config.get("name") or "custom")
            raw_type = config.get("theme_type", "light")
            theme_type = ThemeType.DARK if str(raw_type).lower() == "dark" else ThemeType.LIGHT
            base = self._registry.get_theme("dark" if theme_type == ThemeType.DARK else "light")
            if base is None:
                return None

            seed = dict(base.seed or {})
            mapping = {
                "primary": "primary",
                "success": "success",
                "warning": "warning",
                "error": "danger",
                "danger": "danger",
                "info": "info",
                "link": "link",
            }
            input_seed = config.get("seed") or {}
            for key, target in mapping.items():
                if input_seed.get(key):
                    seed[target] = input_seed[key]

            palette = dict(base.palette or {})
            for family, values in (config.get("palette") or {}).items():
                if isinstance(values, (list, tuple)) and len(values) >= 10:
                    palette[family] = list(values[:10])

            generated_seeds = {
                "primary": seed.get("primary"),
                "success": seed.get("success"),
                "warning": seed.get("warning"),
                "error": seed.get("danger"),
                "info": seed.get("info") or "#909399",
            }
            explicit_palette = config.get("palette") or {}
            generated = build_palettes(
                generated_seeds,
                dark=theme_type == ThemeType.DARK,
                background="#141414",
            )
            for family, values in generated.items():
                if family not in explicit_palette:
                    palette[family] = values

            semantic = dict(base.semantic or {})
            primary_palette = palette.get("primary", [])
            primary_color = seed.get("primary")
            if primary_palette:
                semantic["icon.active"] = primary_color
                semantic["border.hover"] = primary_palette[6] if theme_type == ThemeType.DARK else primary_palette[4]
                semantic["border.focus"] = primary_color
                semantic["fill.selected"] = primary_palette[2] if theme_type == ThemeType.DARK else primary_palette[0]
                semantic["fill.selected_hover"] = primary_palette[3] if theme_type == ThemeType.DARK else primary_palette[1]

            semantic.update(config.get("semantic") or {})

            components = dict(base.components or {})
            for component, tokens in (config.get("components") or {}).items():
                if not isinstance(tokens, dict):
                    continue
                merged = dict(components.get(component) or {})
                merged.update(tokens)
                components[component] = merged

            return ThemeConfig(
                name=name,
                display_name=str(config.get("display_name") or name),
                seed=seed,
                theme_type=theme_type,
                fonts=config.get("fonts") or base.fonts,
                spacing=config.get("spacing") or base.spacing,
                height=config.get("height") or base.height,
                border_radius=config.get("border_radius") or base.border_radius,
                border_width=config.get("border_width") or base.border_width,
                opacity=config.get("opacity") or base.opacity,
                shadow=config.get("shadow") or base.shadow,
                radio=base.radio,
                checkbox=base.checkbox,
                switch=base.switch,
                palette=palette,
                semantic=semantic,
                components=components,
            )
        except Exception as exc:
            print(f"[����] �Զ������ⴴ��ʧ��: {exc}")
            return None

    def unregister_theme(self, theme_name: str):
        """注销主题
        
        Args:
            theme_name: 主题名称
        """
        self._registry.unregister_theme(theme_name)

    def color_with_alpha(self, color: str, alpha: float) -> str:
        """获取带透明度的颜色"""
        if color.startswith('#'):
            color = color[1:]
        if len(color) == 6:
            r = int(color[:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:], 16)
            return f"rgba({r}, {g}, {b}, {alpha})"
        return color


# Global theme instance 全局主题实例
if not hasattr(Theme, '_instance'):
    Theme._instance = Theme()
theme_manager = Theme()
