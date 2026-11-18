"""
轮播图组件
"""

from ..utils.qt_compat import (QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
                               QLabel, Qt, QTimer, Signal, QPropertyAnimation,
                               QEasingCurve, QParallelAnimationGroup, QRect,
                               QApplication, QEvent, mouse_pos)

from .image import XImage
from ..theme import theme_manager


class XCarousel(QWidget):
    """轮播图组件"""
    image_clicked = Signal(int)
    current_page_changed = Signal(int)
    page_changing = Signal(int)

    # 组件 token 缺失时的回退值
    INDICATOR_HEIGHT = 45
    INDICATOR_WIDTH = 8
    INDICATOR_DOT_HEIGHT = 4
    INDICATOR_ACTIVE_WIDTH = 24
    INDICATOR_GAP = 8
    INDICATOR_BOTTOM = 15
    INDICATOR_HIT_SIZE = 24
    ANIMATION_DURATION = 500

    def __init__(self, interval: int = 3000, min_height: int = 200, parent=None,
                 animation_duration: int = None):
        """初始化轮播图组件。

            Args:
                interval: 自动轮播的时间间隔（毫秒）。默认 3000ms (3秒)。
                min_height: 组件的最小高度（像素）。用于确保轮播图在布局中有足够的视觉占位。
                parent: 父组件。
                animation_duration: 切页动画时长（毫秒），0 表示不带动画直接切换。
            """
        super().__init__(parent)
        self.interval = max(1, int(interval or 3000))
        self.min_height = min_height
        self._animation_duration_explicit = animation_duration is not None
        self._animation_duration = max(0, int(animation_duration or 0))
        self._auto_play = True
        self._is_animating = False
        self._anim_group = None
        self._anim_state = None
        # token 应用前先用回退值，保证 _init_ui 期间可用
        self._dot_width = self.INDICATOR_WIDTH
        self._dot_height = self.INDICATOR_DOT_HEIGHT
        self._dot_active_width = self.INDICATOR_ACTIVE_WIDTH
        self._indicator_bottom = self.INDICATOR_BOTTOM
        self._indicator_area_height = self.INDICATOR_HEIGHT

        self._init_ui()
        self._setup_timer()
        self._apply_component_tokens()
        theme_manager.theme_changed.connect(self._on_theme_changed)

    # ---------- 对外属性 ----------

    @property
    def auto_play(self) -> bool:
        return self._auto_play

    @auto_play.setter
    def auto_play(self, value):
        self.set_auto_play(value)

    def is_auto_playing(self) -> bool:
        """当前是否处于自动播放状态（开启且定时器在跑）。"""
        return bool(self._auto_play and self.timer.isActive())

    def set_auto_play(self, enabled: bool):
        """开关自动播放；关闭时立即停表，开启时按当前 interval 启动。"""
        enabled = bool(enabled)
        self._auto_play = enabled
        if not hasattr(self, "timer"):
            return
        if enabled:
            self.timer.start(self.interval)
        else:
            self.timer.stop()

    @property
    def animation_duration(self) -> int:
        return self._animation_duration

    @animation_duration.setter
    def animation_duration(self, value):
        self.set_animation_duration(value)

    def set_animation_duration(self, duration: int):
        """设置切页动画时长（毫秒），0 表示不带动画直接切换。"""
        self._animation_duration_explicit = True
        self._animation_duration = max(0, int(duration or 0))
        return self

    def set_interval(self, interval: int):
        """设置轮播间隔；正在播放时立即按新间隔重启定时器。"""
        self.interval = max(1, int(interval or 1))
        if self._auto_play and self.timer.isActive():
            self.timer.start(self.interval)
        return self

    # ---------- 初始化 ----------

    def _init_ui(self):
        """初始化UI"""
        self.setObjectName("xcarousel")
        self.setMinimumHeight(self.min_height)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        self.stack_widget = QStackedWidget(self)
        self.stack_widget.currentChanged.connect(self._on_current_page_changed)
        self.main_layout.addWidget(self.stack_widget)

        self.indicator_container = QWidget(self)
        self.indicator_container.setObjectName("indicator_container")
        self.indicator_layout = QHBoxLayout(self.indicator_container)
        self.indicator_layout.setContentsMargins(0, 0, 0, self._indicator_bottom)
        self.indicator_layout.setSpacing(self.INDICATOR_GAP)
        self.indicator_layout.setAlignment(Qt.AlignCenter)
        self.indicator_container.setMouseTracking(True)
        self.indicator_container.installEventFilter(self)
        self.setFocusPolicy(Qt.ClickFocus)
        self._sync_indicator_geometry()

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_indicator_geometry()

    def _sync_indicator_geometry(self):
        """把指示器贴到底部，避免首次 resize 之前停在左上角。"""
        height = self._indicator_area_height
        top = max(0, self.height() - height)
        self.indicator_container.setGeometry(0, top, self.width(), height)
        self.indicator_container.raise_()

    # ---------- 主题 token ----------

    @staticmethod
    def _token_px(name: str, fallback: int) -> int:
        raw = theme_manager.component_token("carousel", name, f"{fallback}px")
        try:
            return int(round(float(str(raw).replace("px", "").strip())))
        except (TypeError, ValueError):
            return int(fallback)

    def _apply_component_tokens(self):
        """读取 carousel 组件 token，缺省时回退到类常量。"""
        self._dot_width = self._token_px("indicator_width", self.INDICATOR_WIDTH)
        self._dot_height = self._token_px("indicator_height", self.INDICATOR_DOT_HEIGHT)
        self._dot_active_width = self._token_px("indicator_active_width", self.INDICATOR_ACTIVE_WIDTH)
        self._indicator_bottom = self._token_px("indicator_bottom", self.INDICATOR_BOTTOM)
        self._indicator_area_height = self._token_px("indicator_area_height", self.INDICATOR_HEIGHT)
        self.indicator_layout.setSpacing(self._token_px("indicator_gap", self.INDICATOR_GAP))
        self.indicator_layout.setContentsMargins(0, 0, 0, self._indicator_bottom)

        if not self._animation_duration_explicit:
            raw = theme_manager.component_token("carousel", "animation_duration", self.ANIMATION_DURATION)
            try:
                self._animation_duration = max(0, int(float(str(raw).replace("px", "").strip())))
            except (TypeError, ValueError):
                self._animation_duration = self.ANIMATION_DURATION

        self._sync_indicator_geometry()
        self._update_indicator_style(self.stack_widget.currentIndex())

    def _on_theme_changed(self, *args):
        self._apply_component_tokens()

    # ---------- 页面 ----------

    def add_image_page(self, source, scale_mode: str = "cover"):
        """添加图片页面"""
        fit_mode = {
            "cover": XImage.FitMode.COVER,
            "contain": XImage.FitMode.CONTAIN,
            "fill": XImage.FitMode.FILL
        }.get(scale_mode, XImage.FitMode.COVER)

        image_widget = XImage(
            source=source,
            fit=fit_mode,
            lazy=True,
            min_size=self.min_height,
            parent=self
        )
        image_widget.clicked.connect(
            lambda: self.image_clicked.emit(self.stack_widget.indexOf(image_widget))
        )
        return self.add_page(image_widget)

    def add_page(self, widget: QWidget):
        """添加任意控件作为一页，返回该控件。"""
        if widget is None:
            return None
        index = self.stack_widget.addWidget(widget)
        self._append_indicator()
        if index == 0:
            self._update_indicator_style(0)
        self._preload_around(self.stack_widget.currentIndex())
        return widget

    def _preload_around(self, index: int):
        """预加载当前页与相邻页，其余图片保持懒加载。"""
        for i in (index - 1, index, index + 1):
            if 0 <= i < self.stack_widget.count():
                page = self.stack_widget.widget(i)
                if isinstance(page, XImage):
                    page.load_image()

    def _append_indicator(self):
        dot = QLabel()
        dot.setObjectName("carousel_indicator")
        dot.setProperty("active", "false")
        dot.setProperty("hover", "false")
        dot.setFixedSize(self._dot_width, self._dot_height)
        # 点击/悬停统一由指示器容器按扩大后的热区处理
        dot.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.indicator_layout.addWidget(dot)
        return dot

    def remove_page(self, index: int) -> bool:
        """移除指定页及其指示器，越界返回 False。"""
        if not (0 <= index < self.stack_widget.count()):
            return False
        if self._is_animating:
            self._abort_animation()

        widget = self.stack_widget.widget(index)
        self.stack_widget.removeWidget(widget)
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()

        if index < self.indicator_layout.count():
            dot = self.indicator_layout.itemAt(index).widget()
            if dot is not None:
                self.indicator_layout.removeWidget(dot)
                dot.setParent(None)
                dot.deleteLater()

        self._update_indicator_style(self.stack_widget.currentIndex())
        return True

    def clear(self):
        """清空所有页面与指示器。"""
        if self._is_animating:
            self._abort_animation()
        while self.stack_widget.count():
            widget = self.stack_widget.widget(0)
            self.stack_widget.removeWidget(widget)
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        while self.indicator_layout.count():
            item = self.indicator_layout.takeAt(0)
            dot = item.widget()
            if dot is not None:
                dot.setParent(None)
                dot.deleteLater()

    def _dot_index_at(self, pos):
        """把指示器容器内的坐标映射到最近的圆点，热区至少 24×24。"""
        half = self.INDICATOR_HIT_SIZE // 2
        best_index, best_distance = -1, None
        for i in range(self.indicator_layout.count()):
            dot = self.indicator_layout.itemAt(i).widget()
            if dot is None:
                continue
            geometry = dot.geometry()
            center = geometry.center()
            dx = abs(pos.x() - center.x())
            dy = abs(pos.y() - center.y())
            if dx > max(half, geometry.width() // 2 + 4):
                continue
            if dy > max(half, geometry.height() // 2 + 4):
                continue
            if best_distance is None or dx < best_distance:
                best_index, best_distance = i, dx
        return best_index

    def _set_dot_hover(self, index: int):
        self.indicator_container.setCursor(
            Qt.PointingHandCursor if index >= 0 else Qt.ArrowCursor
        )
        for i in range(self.indicator_layout.count()):
            dot = self.indicator_layout.itemAt(i).widget()
            if dot is None:
                continue
            want = "true" if i == index else "false"
            if dot.property("hover") == want:
                continue
            dot.setProperty("hover", want)
            dot.style().unpolish(dot)
            dot.style().polish(dot)

    def eventFilter(self, obj, event):
        if obj is self.indicator_container:
            event_type = event.type()
            if event_type == QEvent.MouseMove:
                self._set_dot_hover(self._dot_index_at(mouse_pos(event)))
            elif event_type == QEvent.Leave:
                self._set_dot_hover(-1)
            elif event_type == QEvent.MouseButtonRelease:
                if event.button() == Qt.LeftButton:
                    index = self._dot_index_at(mouse_pos(event))
                    if index >= 0:
                        self.set_current_page(index)
                        event.accept()
                        return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event):
        count = self.get_page_count()
        current = self.get_current_page()
        key = event.key()
        if count > 0 and key in (Qt.Key_Left, Qt.Key_Right):
            step = -1 if key == Qt.Key_Left else 1
            self.set_current_page((current + step) % count)
            event.accept()
            return
        if count > 0 and key in (Qt.Key_Home, Qt.Key_End):
            self.set_current_page(0 if key == Qt.Key_Home else count - 1)
            event.accept()
            return
        super().keyPressEvent(event)

    def _switch_to_page(self, index: int) -> bool:
        """切换到指定页面（带滑动动画）。

        Args:
            index: 目标页索引，越界或与当前页相同时返回 False。

        Returns:
            bool: 是否真正发起了切换。
        """
        count = self.stack_widget.count()
        if not (0 <= index < count):
            return False
        current_idx = self.stack_widget.currentIndex()
        if index == current_idx:
            return False
        if self._is_animating:
            return False

        current_widget = self.stack_widget.widget(current_idx)
        new_widget = self.stack_widget.widget(index)
        if current_widget is None or new_widget is None:
            return False

        if self._animation_duration <= 0:
            self.page_changing.emit(index)
            self.stack_widget.setCurrentIndex(index)
            self._update_indicator_style(index)
            return True

        self.page_changing.emit(index)
        self._is_animating = True
        width = self.width()
        height = self.height()
        direction = 1 if index > current_idx else -1

        current_widget.setGeometry(0, 0, width, height)
        new_widget.setGeometry(width * direction, 0, width, height)
        current_widget.show()
        new_widget.show()

        group = QParallelAnimationGroup(self)

        current_anim = QPropertyAnimation(current_widget, b"geometry", group)
        current_anim.setDuration(self._animation_duration)
        current_anim.setStartValue(QRect(0, 0, width, height))
        current_anim.setEndValue(QRect(-width * direction, 0, width, height))
        current_anim.setEasingCurve(QEasingCurve.OutCubic)

        new_anim = QPropertyAnimation(new_widget, b"geometry", group)
        new_anim.setDuration(self._animation_duration)
        new_anim.setStartValue(QRect(width * direction, 0, width, height))
        new_anim.setEndValue(QRect(0, 0, width, height))
        new_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._anim_group = group
        self._anim_state = (current_widget, new_widget, index)
        group.finished.connect(self._finish_switch)
        group.start()

        self._update_indicator_style(index)
        return True

    def _finish_switch(self):
        """结束切换：几何复位、切到目标页、复位动画状态。"""
        state = self._anim_state
        self._anim_state = None
        self._is_animating = False
        if state is not None:
            current_widget, new_widget, index = state
            width = self.width()
            height = self.height()
            for widget in (current_widget, new_widget):
                if widget is not None:
                    widget.setGeometry(0, 0, width, height)
            if new_widget is not None:
                self.stack_widget.setCurrentIndex(index)
                new_widget.show()
            if current_widget is not None and current_widget is not new_widget:
                current_widget.hide()

        group = self._anim_group
        self._anim_group = None
        if group is not None:
            group.deleteLater()

    def _abort_animation(self):
        """中断动画并立刻落位（resize / 隐藏时用）。"""
        group = self._anim_group
        if group is not None:
            group.stop()
        self._finish_switch()

    def _update_indicator_style(self, active_index: int):
        """更新指示器样式"""
        for i in range(self.indicator_layout.count()):
            dot = self.indicator_layout.itemAt(i).widget()
            if dot:
                is_active = (i == active_index)
                dot.setProperty("active", "true" if is_active else "false")
                width = self._dot_active_width if is_active else self._dot_width
                dot.setFixedSize(width, self._dot_height)
                dot.style().unpolish(dot)
                dot.style().polish(dot)

    def _next_page(self):
        try:
            count = self.get_page_count()
            if count <= 1 or self._is_animating:
                return

            focus_widget = QApplication.focusWidget()
            if (focus_widget is not None
                    and self.isAncestorOf(focus_widget)
                    and focus_widget.testAttribute(Qt.WA_InputMethodEnabled)):
                return

            next_idx = (self.stack_widget.currentIndex() + 1) % count
            self._switch_to_page(next_idx)
        except (KeyboardInterrupt, RuntimeError):
            pass

    def set_current_page(self, index: int) -> bool:
        """设置当前页。

        Returns:
            bool: 是否真正发起了切换；越界、相同页、动画中返回 False。
        """
        changed = self._switch_to_page(index)
        if changed and self._auto_play:
            self.timer.stop()
            self.timer.start(self.interval)
        return changed

    def get_page_count(self):
        """获取总页数"""
        return self.stack_widget.count()

    def get_current_page(self):
        """获取当前页索引"""
        return self.stack_widget.currentIndex()

    def _setup_timer(self):
        """设置自动播放定时器"""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._next_page)
        self.destroyed.connect(self.timer.stop)
        if self._auto_play:
            self.timer.start(self.interval)

    def resizeEvent(self, event):
        """处理尺寸变化"""
        super().resizeEvent(event)
        if self._is_animating:
            self._abort_animation()
        self._sync_indicator_geometry()

    def enterEvent(self, event):
        """鼠标进入，暂停播放"""
        if self._auto_play:
            self.timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event):
        """鼠标离开，恢复播放"""
        if self._auto_play:
            self.timer.start(self.interval)
        super().leaveEvent(event)

    def _on_current_page_changed(self, index: int):
        """页面切换回调"""
        self._preload_around(index)
        self.current_page_changed.emit(index)
