"""
XWidget 组件 - 基础容器组件

支持明暗主题切换的无边框窗口容器，带阴影效果和标题栏。
"""
import ctypes
import sys
from ctypes import byref, c_int, Structure, c_long, c_uint, c_void_p

from ..utils.qt_compat import (
    QWidget, QVBoxLayout, QFrame, QIcon, Qt, QByteArray, QPoint, QRect,
    QPropertyAnimation, QParallelAnimationGroup, QEasingCurve, QPushButton, QLabel,
    QApplication, QCursor, QGraphicsOpacityEffect, QTimer, QEvent, QAbstractButton,
    QLineEdit, QComboBox, QAbstractSpinBox,
)

from .title_bar import XTitleBar
from ..utils.background import BackgroundMixin
from ..icon import IconName, XIcon

_IS_WINDOWS = sys.platform == "win32"

WS_CAPTION = 0x00C00000
WS_SYSMENU = 0x00080000
WS_THICKFRAME = 0x00040000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
GWL_STYLE = -16
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_FRAMECHANGED = 0x0020
DWMWA_TRANSITIONS_FORCEDISABLED = 3
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2
DWMWA_NCRENDERING_POLICY = 2
DWMNCRP_USEWINDOWSTYLE = 0
DWMNCRP_DISABLED = 1
WM_NCHITTEST = 0x0084
WM_NCMOUSEMOVE = 0x00A0
WM_NCLBUTTONDOWN = 0x00A1
WM_NCLBUTTONUP = 0x00A2
WM_NCMOUSELEAVE = 0x02A2
HTMAXBUTTON = 9

if _IS_WINDOWS:
    from ctypes import windll, wintypes


# Windows 结构体定义
class POINT(Structure):
    _fields_ = [("x", c_long), ("y", c_long)]


class RECT(Structure):
    _fields_ = [("left", c_long), ("top", c_long), ("right", c_long), ("bottom", c_long)]


class MINMAXINFO(Structure):
    _fields_ = [
        ("ptReserved", POINT),
        ("ptMaxSize", POINT),
        ("ptMaxPosition", POINT),
        ("ptMinTrackSize", POINT),
        ("ptMaxTrackSize", POINT),
    ]


class MONITORINFO(Structure):
    _fields_ = [
        ("cbSize", c_uint),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", c_uint),
    ]


class NCCALCSIZE_PARAMS(Structure):
    _fields_ = [
        ("rgrc", RECT * 3),
        ("lppos", c_void_p),
    ]


class XWidget(QWidget, BackgroundMixin):
    MINMAXINFO = MINMAXINFO
    MONITORINFO = MONITORINFO

    def __init__(self,
                 title: str = "",
                 logo: str = None,
                 show_min: bool = True,
                 show_max: bool = True,
                 show_close: bool = True,
                 show_dark: bool = True,
                 parent=None,
                 first_show_fade: bool = True,
                 auto_size_on_first_show: bool = True,
                 center_on_first_show: bool = True,
                 show_animation: bool = True,
                 show_duration: int = 180,
                 show_offset: int = 8,
                 content_background=None,
                 ):
        """初始化自定义无边框窗口容器。

            Args:
                title: 窗口标题。
                logo: 图标路径或 IconName 枚举。
                show_min: 是否显示最小化按钮。
                show_max: 是否显示最大化/还原按钮。
                show_close: 是否显示关闭按钮。
                show_dark: 是否支持深色模式切换/适配。
                parent: 父组件。
                first_show_fade: 首次显示是否播放 150ms 内容淡入。
                auto_size_on_first_show: 首次显示是否按内容 sizeHint 放大窗口。
                center_on_first_show: 首次显示是否自动居中。
                show_animation: 隐藏后再次显示时是否播放淡入 + 上浮动画。
                show_duration: 唤起动画时长（毫秒）。
                show_offset: 唤起动画上浮像素。
            """
        super().__init__(parent)
        self.is_max = None
        self.setObjectName("xwidget")
        self._title = title
        self.setWindowTitle(title)
        self._logo = logo
        self._show_min = show_min
        self._show_max = show_max
        self._show_close = show_close
        self._show_dark = show_dark
        self._is_first_show = True
        self._content_mounted = False
        self._pending_contents = []
        self._native_style_applied = False
        self._first_show_prepared = False
        self._nc_render_disabled = False
        self.title_bar = None

        self.first_show_fade = bool(first_show_fade)
        self.auto_size_on_first_show = bool(auto_size_on_first_show)
        self.center_on_first_show = bool(center_on_first_show)
        self.show_animation = bool(show_animation)
        self.show_duration = max(0, int(show_duration))
        self.show_offset = max(0, int(show_offset))
        self._show_ani = None
        self._show_target_pos = None
        self._was_minimized = False

        if _IS_WINDOWS:
            self.setWindowFlags(Qt.Window | Qt.WindowMinMaxButtonsHint)
        else:
            flags = Qt.Window | Qt.WindowSystemMenuHint
            if show_min:
                flags |= Qt.WindowMinimizeButtonHint
            if show_max:
                flags |= Qt.WindowMaximizeButtonHint
            if show_close:
                flags |= Qt.WindowCloseButtonHint
            self.setWindowFlags(flags)

        if _IS_WINDOWS:
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setAttribute(Qt.WA_OpaquePaintEvent, False)

        self._setup_base_ui()
        self.base_container.setObjectName("XWidgetContent")
        self._init_background(
            content_background, self.base_container, "QFrame#XWidgetContent"
        )

        if not _IS_WINDOWS and self.title_bar is not None:
            self.title_bar.hide()

    def show(self):
        if _IS_WINDOWS and not self._native_style_applied:
            self._apply_native_style()
            self._native_style_applied = True
        is_first = self._is_first_show and not self._first_show_prepared
        if is_first:
            if not self._first_show_prepared:
                self._prepare_first_show()
        elif self.show_animation and not self.isVisible() and not self._was_minimized:
            self._prepare_show_animation()
        elif not self.show_animation:
            self.setWindowOpacity(1.0)
        super().show()
        self.setUpdatesEnabled(True)
        if _IS_WINDOWS:
            self._apply_corner_preference()
            self._schedule_corner_preference()
        if not is_first and self._show_ani is not None:
            self._show_ani.start()

    def _prepare_show_animation(self):
        """隐藏→显示时准备淡入 + 上浮动画"""
        if self.show_duration <= 0:
            self.setWindowOpacity(1.0)
            return
        self._show_target_pos = QPoint(self.pos())
        self.setWindowOpacity(0.0)
        if self.show_offset:
            self.move(self._show_target_pos.x(),
                      self._show_target_pos.y() + self.show_offset)
        group = QParallelAnimationGroup(self)
        fade = QPropertyAnimation(self, b"windowOpacity", group)
        fade.setDuration(self.show_duration)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.OutCubic)
        group.addAnimation(fade)
        if self.show_offset:
            move = QPropertyAnimation(self, b"pos", group)
            move.setDuration(self.show_duration)
            move.setStartValue(self.pos())
            move.setEndValue(self._show_target_pos)
            move.setEasingCurve(QEasingCurve.OutCubic)
            group.addAnimation(move)
        group.finished.connect(self._on_show_animation_finished)
        self._show_ani = group

    def _on_show_animation_finished(self):
        self._show_ani = None
        if self.windowOpacity() < 1.0:
            self.setWindowOpacity(1.0)
        if _IS_WINDOWS:
            self._apply_corner_preference()

    def stop_show_animation(self):
        """立即结束唤起动画并恢复到目标位置（供外部尺寸动画前调用）"""
        anim = self._show_ani
        if anim is not None:
            anim.stop()
            self._show_ani = None
            if self._show_target_pos is not None:
                self.move(self._show_target_pos)
        self.setWindowOpacity(1.0)
        if _IS_WINDOWS:
            self._apply_corner_preference()
            self._schedule_corner_preference(50)

    def is_show_animating(self) -> bool:
        return self._show_ani is not None

    def hideEvent(self, event):
        anim = self._show_ani
        if anim is not None:
            anim.stop()
            self._show_ani = None
            if self._show_target_pos is not None:
                self.move(self._show_target_pos)
        super().hideEvent(event)

    def _prepare_first_show(self):
        self._first_show_prepared = True
        pending = list(self._pending_contents)
        if pending and self.auto_size_on_first_show:
            max_width = 0
            max_height = 0
            for content in pending:
                content.ensurePolished()
                hint = content.sizeHint()
                max_width = max(max_width, hint.width())
                max_height = max(max_height, hint.height())
            if max_width > 0 or max_height > 0:
                self.resize(
                    max(self.width(), max_width),
                    max(self.height(), max_height),
                )
        if self.center_on_first_show:
            self.move(self._get_centered_pos())
        self._mount_pending_contents()
        if self.first_show_fade:
            self._fade_in_container()

    def _apply_corner_preference(self):
        """恢复 Windows 11 DWM 原生圆角偏好。"""
        if not _IS_WINDOWS:
            return
        try:
            if sys.getwindowsversion().build < 22000:
                return
            if self.isMinimized() or self.isMaximized() or self.isFullScreen():
                return
            hwnd = self.winId().__int__()
            if not hwnd:
                return
            preference = c_int(DWMWCP_ROUND)
            windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_WINDOW_CORNER_PREFERENCE,
                byref(preference),
                ctypes.sizeof(preference),
            )
        except Exception:
            pass

    def _schedule_corner_preference(self, delay_ms: int = None):
        if not _IS_WINDOWS:
            return
        if delay_ms is None:
            delay_ms = max(0, self.show_duration) + 50
        QTimer.singleShot(max(0, int(delay_ms)), self._apply_corner_preference)

    def _apply_native_style(self):
        if not _IS_WINDOWS:
            return
        hwnd = self.winId().__int__()

        user32 = windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_STYLE)
        style |= (
            WS_CAPTION
            | WS_SYSMENU
            | WS_THICKFRAME
            | WS_MINIMIZEBOX
            | WS_MAXIMIZEBOX
        )
        user32.SetWindowLongW(hwnd, GWL_STYLE, style)

        class MARGINS(Structure):
            _fields_ = [("left", c_int), ("right", c_int), ("top", c_int), ("bottom", c_int)]

        margins = MARGINS(1, 1, 1, 1)
        try:
            windll.dwmapi.DwmExtendFrameIntoClientArea(hwnd, byref(margins))
        except Exception:
            pass

        try:
            windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_TRANSITIONS_FORCEDISABLED, byref(c_int(0)), 4
            )
            windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, byref(c_int(1)), 4
            )
        except Exception:
            pass

        self._apply_corner_preference()

        if self._is_first_show:
            try:
                windll.dwmapi.DwmSetWindowAttribute(
                    hwnd,
                    DWMWA_NCRENDERING_POLICY,
                    byref(c_int(DWMNCRP_DISABLED)),
                    4,
                )
                self._nc_render_disabled = True
            except Exception:
                self._nc_render_disabled = False

        user32.SetWindowPos(
            hwnd,
            0,
            0,
            0,
            0,
            0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_FRAMECHANGED,
        )

    def _set_max_button_hover(self, hovered: bool):
        if not self.title_bar:
            return
        max_btn = getattr(self.title_bar, "max_button", None)
        if max_btn is None:
            return
        if not max_btn.isVisible():
            hovered = False
        max_btn.set_native_hover(hovered)

    def nativeEvent(self, event_type, message):
        """处理 Windows 原生消息，实现无边框窗口的缩放、拖拽及 Snap Layouts"""
        if not _IS_WINDOWS or event_type != QByteArray(b"windows_generic_MSG"):
            return super().nativeEvent(event_type, message)

        msg = wintypes.MSG.from_address(message.__int__())

        # 状态保护：窗口被禁用时不拦截消息
        if not self.isEnabled():
            return False, 0

        if msg.message == 0x000F and self._nc_render_disabled:
            QTimer.singleShot(0, self._restore_nc_rendering)

        if msg.message == WM_NCMOUSELEAVE:
            self._set_max_button_hover(False)
        elif msg.message == WM_NCMOUSEMOVE:
            self._set_max_button_hover(msg.wParam == HTMAXBUTTON)

        # 防止无边框窗口残影
        if msg.message == 0x0083:  # WM_NCCALCSIZE
            if msg.wParam and windll.user32.IsZoomed(msg.hWnd):
                params = ctypes.cast(
                    msg.lParam, ctypes.POINTER(NCCALCSIZE_PARAMS)
                ).contents
                h_monitor = windll.user32.MonitorFromWindow(msg.hWnd, 2)
                monitor_info = self.MONITORINFO()
                monitor_info.cbSize = ctypes.sizeof(monitor_info)
                if windll.user32.GetMonitorInfoW(h_monitor, byref(monitor_info)):
                    work_rect = monitor_info.rcWork
                    params.rgrc[0].left = work_rect.left
                    params.rgrc[0].top = work_rect.top
                    params.rgrc[0].right = work_rect.right
                    params.rgrc[0].bottom = work_rect.bottom
            return True, 0
        if msg.message == 0x0086:  # WM_NCACTIVATE
            return True, 1

        # 最大化不遮挡任务栏
        if msg.message == 0x0024:  # WM_GETMINMAXINFO
            info = ctypes.cast(msg.lParam, ctypes.POINTER(self.MINMAXINFO)).contents

            # 获取显示器信息和工作区
            h_monitor = windll.user32.MonitorFromWindow(msg.hWnd, 2)
            monitor_info = self.MONITORINFO()
            monitor_info.cbSize = ctypes.sizeof(monitor_info)
            windll.user32.GetMonitorInfoW(h_monitor, byref(monitor_info))

            # 计算最大化位置
            work_rect = monitor_info.rcWork
            screen_rect = monitor_info.rcMonitor
            info.ptMaxPosition.x = work_rect.left - screen_rect.left
            info.ptMaxPosition.y = work_rect.top - screen_rect.top
            info.ptMaxSize.x = work_rect.right - work_rect.left
            info.ptMaxSize.y = work_rect.bottom - work_rect.top

            return True, 0

        # 判定鼠标在窗口哪个部位 (WM_NCHITTEST)
        if msg.message == WM_NCHITTEST:
            # 获取屏幕物理坐标
            x = ctypes.c_short(msg.lParam & 0xFFFF).value
            y = ctypes.c_short(msg.lParam >> 16).value

            # 获取窗口物理矩形
            rect = wintypes.RECT()
            windll.user32.GetWindowRect(msg.hWnd, byref(rect))

            # 计算相对坐标
            lx = x - rect.left
            ly = y - rect.top
            w = rect.right - rect.left
            h = rect.bottom - rect.top

            dpr = self.devicePixelRatioF()
            qt_local_pos = QPoint(int(lx / dpr), int(ly / dpr))

            max_btn = None
            max_hovered = False
            if self.title_bar and self.title_bar.isVisible():
                max_btn = getattr(self.title_bar, "max_button", None)
                if max_btn is not None and max_btn.isVisible():
                    btn_rect = QRect(
                        max_btn.mapTo(self, QPoint(0, 0)),
                        max_btn.size(),
                    )
                    max_hovered = btn_rect.contains(qt_local_pos)
            self._set_max_button_hover(max_hovered)

            # 获取缩放边距
            bw = windll.user32.GetSystemMetrics(32) + windll.user32.GetSystemMetrics(92)

            # 判定缩放边缘
            if ly < bw:
                if lx < bw: return True, 13  # HTTOPLEFT
                if lx >= w - bw: return True, 14  # HTTOPRIGHT
                return True, 12  # HTTOP
            if ly >= h - bw:
                if lx < bw: return True, 16  # HTBOTTOMLEFT
                if lx >= w - bw: return True, 17  # HTBOTTOMRIGHT
                return True, 15  # HTBOTTOM
            if lx < bw: return True, 10  # HTLEFT
            if lx >= w - bw: return True, 11  # HTRIGHT

            # 判定标题栏及子控件
            if self.title_bar and self.title_bar.isVisible():
                # 最大化按钮：返回 HTMAXBUTTON，让 Windows 11 显示 Snap Layouts
                if max_hovered:
                    return True, HTMAXBUTTON

                title_rect = self.title_bar.geometry()

                if title_rect.contains(qt_local_pos):
                    # 检查鼠标下方的子控件
                    child_pos = self.title_bar.mapFromParent(qt_local_pos)
                    child = self.title_bar.childAt(child_pos)

                    # 只有真正的交互控件交给 Qt；标题/logo 等 QLabel 允许拖动
                    if child and self._is_titlebar_interactive(child):
                        return False, 0

                    # 否则返回 HTCAPTION，触发系统拖拽
                    return True, 2

        # 处理 Snap Layouts 的点击模拟
        if msg.message in (WM_NCLBUTTONDOWN, WM_NCLBUTTONUP):
            if msg.wParam == HTMAXBUTTON:
                max_btn = getattr(self.title_bar, 'max_button', None)
                if max_btn and self.isEnabled():
                    self._set_max_button_hover(True)
                    if msg.message == WM_NCLBUTTONDOWN:
                        max_btn.setDown(True)
                    else:
                        max_btn.setDown(False)
                        max_btn.click()
                return True, 0

        return super().nativeEvent(event_type, message)

    def _is_titlebar_interactive(self, child: QWidget) -> bool:
        """判断标题栏子控件是否需要自己处理鼠标事件"""
        if child is None:
            return False

        widget = child
        while widget is not None and widget is not self.title_bar:
            if widget.property("titleBarInteractive"):
                return True
            widget = widget.parentWidget()

        if child.accessibleName():
            return True

        return isinstance(
            child,
            (QAbstractButton, QLineEdit, QComboBox, QAbstractSpinBox),
        )

    def changeEvent(self, event):
        if event.type() == QEvent.WindowStateChange:
            self.is_max = self.isMaximized()
            if self.isMinimized():
                self._was_minimized = True
                if self._show_ani is not None:
                    self._show_ani.stop()
                    self._show_ani = None
                    self._show_target_pos = None
                self.setWindowOpacity(1.0)
            elif self._was_minimized:
                self._was_minimized = False
                self._show_ani = None
                self._show_target_pos = None
                self.setWindowOpacity(1.0)
            if self.title_bar:
                max_button = getattr(self.title_bar, "max_button", None)
                if max_button is not None:
                    icon = IconName.OFF_SCREEN if self.is_max else IconName.FULL_SCREEN
                    max_button.setButtonIcon(icon)
            if (
                _IS_WINDOWS
                and not self.isMinimized()
                and not self.isMaximized()
                and not self.isFullScreen()
            ):
                self._apply_corner_preference()
                self._schedule_corner_preference(50)
        super().changeEvent(event)

    def showEvent(self, event):
        if self._is_first_show:
            if not self._first_show_prepared:
                self._prepare_first_show()
            self._is_first_show = False
            QTimer.singleShot(100, self._restore_nc_rendering)
        elif self._show_ani is None and not self.isMinimized():
            self.setWindowOpacity(1.0)
        super().showEvent(event)
        if _IS_WINDOWS:
            self._apply_corner_preference()

    def _restore_nc_rendering(self):
        if not _IS_WINDOWS or not self._nc_render_disabled:
            return
        try:
            windll.dwmapi.DwmSetWindowAttribute(
                self.winId().__int__(),
                DWMWA_NCRENDERING_POLICY,
                byref(c_int(DWMNCRP_USEWINDOWSTYLE)),
                4,
            )
        except Exception:
            pass
        self._nc_render_disabled = False

    def _mount_pending_contents(self):
        """将首次显示前收集的内容一次性挂载到布局"""
        if self._content_mounted:
            return
        for content in self._pending_contents:
            self.base_container_layout.addWidget(content)
            content.show()
        self._pending_contents.clear()
        self._content_mounted = True

    def _fade_in_container(self, duration: int = 150):
        """对内容容器做一次短淡入"""
        if not self.first_show_fade:
            return
        if self.base_container_layout.count() == 0:
            return

        self.base_container.setAttribute(Qt.WA_StaticContents, True)
        self.content_opacity_effect = QGraphicsOpacityEffect(self.base_container)
        self.content_opacity_effect.setOpacity(0.0)
        self.base_container.setGraphicsEffect(self.content_opacity_effect)

        self.content_fade_ani = QPropertyAnimation(
            self.content_opacity_effect, b"opacity", self
        )
        self.content_fade_ani.setDuration(duration)
        self.content_fade_ani.setStartValue(0.0)
        self.content_fade_ani.setEndValue(1.0)
        self.content_fade_ani.setEasingCurve(QEasingCurve.OutCubic)

        def on_finished():
            try:
                self.base_container.setGraphicsEffect(None)
                self.base_container.setAttribute(Qt.WA_StaticContents, False)
            except RuntimeError:
                pass

        self.content_fade_ani.finished.connect(on_finished)
        self.content_fade_ani.start()

    def _get_centered_pos(self) -> QPoint:
        """
        计算主窗口居中的目标坐标（静默计算，不执行移动）

        Returns:
            QPoint: 窗口左上角应该移动到的目标坐标
        """
        # 1. 确定目标屏幕：优先选择鼠标指针所在的屏幕，这比 primaryScreen 更智能
        screen = QApplication.screenAt(QCursor.pos())
        if not screen:
            screen = QApplication.primaryScreen()

        # 2. 获取该屏幕的可用几何区域（排除任务栏/工具栏）
        avail_geom = screen.availableGeometry()

        # 3. 智能尺寸自适应（安全检查）
        limit_w = int(avail_geom.width() * 0.9)
        limit_h = int(avail_geom.height() * 0.9)

        curr_w = self.width()
        curr_h = self.height()

        # 如果窗口预设尺寸太大，强制 resize 以适应屏幕
        if curr_w > limit_w or curr_h > limit_h:
            ratio = min(limit_w / curr_w, limit_h / curr_h)
            curr_w = int(curr_w * ratio)
            curr_h = int(curr_h * ratio)
            self.resize(curr_w, curr_h)

        # 4. 精准居中计算
        # 计算公式：屏幕起始点 + (屏幕宽度 - 窗口宽度) / 2
        target_x = avail_geom.x() + (avail_geom.width() - curr_w) // 2
        target_y = avail_geom.y() + (avail_geom.height() - curr_h) // 2

        # 5. 边界防御：确保标题栏不会被推到屏幕上方边缘之外（否则无法拖动）
        # 在 Windows 下，y 坐标至少应等于 avail_geom.y()
        final_x = max(avail_geom.x(), target_x)
        final_y = max(avail_geom.y(), target_y)

        return QPoint(final_x, final_y)

    def _setup_base_ui(self):
        self.base_main_layout = QVBoxLayout(self)
        self.base_main_layout.setContentsMargins(0, 0, 0, 0)
        self.base_main_layout.setSpacing(0)

        self.base_main_frame = QFrame(self)
        self.base_main_frame.setObjectName("MainFrame")
        self.base_main_layout.addWidget(self.base_main_frame)

        self.frame_layout = QVBoxLayout(self.base_main_frame)
        self.frame_layout.setContentsMargins(0, 0, 0, 0)
        self.frame_layout.setSpacing(0)

        # --- 自定义标题栏 ---
        self.title_bar = XTitleBar(
            title=self._title,
            logo=self._logo,
            show_min=self._show_min,
            show_max=self._show_max,
            show_close=self._show_close,
            show_dark=self._show_dark,
            parent=self
        )

        self.title_bar.windowMinimumed.connect(self.showMinimized)
        self.title_bar.windowsMaxOrNor.connect(self._handle_max_normal)
        self.title_bar.windowClosed.connect(self.close)
        self.frame_layout.addWidget(self.title_bar, 0)

        # 创建一个专门存放内容的容器
        base_container = QFrame(self.base_main_frame)
        self.base_container = base_container
        self.base_container_layout = QVBoxLayout(base_container)
        self.base_container_layout.setContentsMargins(0, 0, 0, 0)
        self.base_container_layout.setSpacing(0)
        self.base_container_layout.setAlignment(Qt.AlignTop)
        self.frame_layout.addWidget(base_container, 1)

    def _handle_max_normal(self):
        if self.is_max:
            self.showNormal()
        else:
            self.showMaximized()

    def set_content_background(self, value):
        """Set the content surface background without affecting the title bar."""
        return self.set_background(value)

    def content_background(self):
        """Return the current content background setting."""
        return self.background()

    def addWidget(self, widget: QWidget):
        if not self._content_mounted:
            # 首次显示前先收集，避免多次调用互相覆盖
            widget.setParent(self)
            widget.hide()
            self._pending_contents.append(widget)
        else:
            self.base_container_layout.addWidget(widget)
        return self

    def addLayout(self, layout):
        """添加布局到内容区域

        Args:
            layout: 要添加的布局

        Returns:
            self (支持链式调用)
        """
        if not self._content_mounted:
            # 创建一个临时的透明容器来承载这个布局
            container = QWidget()
            container.setAttribute(Qt.WA_TransparentForMouseEvents, False)
            container.setLayout(layout)
            # 复用 addWidget 的逻辑
            return self.addWidget(container)
        else:
            self.base_container_layout.addLayout(layout)
        return self

    def set_title(self, title: str) -> 'XWidget':
        """设置窗口标题

        Args:
            title: 窗口标题

        Returns:
            self (支持链式调用)
        """
        self._title = title
        self.setWindowTitle(title)
        self.title_bar.set_title(title)
        return self

    def set_logo(self, icon) -> 'XWidget':
        """设置窗口图标

        Args:
            icon: 图标路径、图标名称、IconName 或 QIcon 对象

        Returns:
            self (支持链式调用)
        """
        self._logo = icon

        window_icon = None
        try:
            if isinstance(icon, str):
                lower = icon.lower()
                if icon.startswith(":") or lower.endswith(
                    (".png", ".svg", ".jpg", ".jpeg", ".ico", ".bmp")
                ):
                    window_icon = QIcon(icon)
                else:
                    window_icon = XIcon.get(name=icon, size=18).icon()
            elif isinstance(icon, QIcon):
                window_icon = icon
            elif icon is not None:
                window_icon = XIcon.get(name=icon, size=18).icon()
        except Exception:
            window_icon = None

        if window_icon is not None:
            self.setWindowIcon(window_icon)

        if self.title_bar is not None:
            self.title_bar.set_logo(icon)
        return self

    def hide_title_bar(self) -> 'XWidget':
        """隐藏标题栏

        Returns:
            self (支持链式调用)
        """
        self.title_bar.hide()
        return self

    def hide_minimize_button(self) -> 'XWidget':
        """隐藏最小化按钮

        Returns:
            self (支持链式调用)
        """
        if hasattr(self.title_bar, 'min_button'):
            self.title_bar.min_button.hide()
        return self

    def hide_maximize_button(self) -> 'XWidget':
        """隐藏最大化按钮

        Returns:
            self (支持链式调用)
        """
        if hasattr(self.title_bar, 'max_button'):
            self.title_bar.max_button.hide()
        return self

    def hide_theme_button(self) -> 'XWidget':
        """隐藏主题切换按钮

        Returns:
            self (支持链式调用)
        """
        if hasattr(self.title_bar, 'theme_btn'):
            self.title_bar.theme_btn.hide()
        return self

    def add_title_bar_widget(self, widget):
        if self.title_bar:
            self.title_bar.add_widget(widget)
        return self
