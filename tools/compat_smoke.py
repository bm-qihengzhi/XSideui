"""XSideUI 跨绑定冒烟测试（PySide2 / PySide6）

用法:
    set QT_QPA_PLATFORM=offscreen && python tools/compat_smoke.py
    QT_QPA_PLATFORM=offscreen python tools/compat_smoke.py

退出码 0 表示通过，1 表示存在失败项。
"""

import os
import re
import sys
import tempfile
import time
import warnings
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from xsideui.utils.qt_compat import (  # noqa: E402
    QApplication,
    QColor,
    QEvent,
    QHBoxLayout,
    QKeyEvent,
    QMouseEvent,
    QPoint,
    QPointF,
    QPixmap,
    QScrollBar,
    QSize,
    QVariantAnimation,
    QAbstractItemView,
    QVBoxLayout,
    QWidget,
    Qt,
    QT_MODULE,
    QT_VERSION,
    get_font_families,
)

PLACEHOLDER = re.compile(r"\{[A-Za-z0-9_]+\}")

# zipimport 场景的子进程脚本：从 zip 导入 xsideui 并验证内置译文
_ZIP_I18N_CHECK_CODE = '''\
import os
import sys

ZIP = sys.argv[1]
sys.path.insert(0, ZIP)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import xsideui  # noqa: E402
assert str(xsideui.__file__).replace("\\\\", "/").startswith(
    ZIP.replace("\\\\", "/")), "xsideui not loaded from zip: " + str(xsideui.__file__)

from xsideui import XI18N  # noqa: E402
from xsideui.utils.qt_compat import QCoreApplication  # noqa: E402

app = QCoreApplication([])
XI18N.set_language("zh_CN")
zh = QCoreApplication.translate("XSideUI", "Submit")
assert zh == "发送", "zh_CN expected 发送, got " + repr(zh)

XI18N.set_language("en_US")
en = QCoreApplication.translate("XSideUI", "Submit")
assert en != "发送", "en_US should not return zh text, got " + repr(en)

XI18N.set_language("zh_CN")
zh2 = QCoreApplication.translate("XSideUI", "Submit")
assert zh2 == "发送", "zh_CN roundtrip expected 发送, got " + repr(zh2)

assert XI18N.app_translator is not None, "app_translator lost"
print("ZIP I18N OK:", zh, "->", en, "->", zh2)
'''


def image_sample_color(image):
    best = None
    for y in range(image.height()):
        for x in range(image.width()):
            color = QColor(image.pixel(x, y))
            if color.alpha() <= 128:
                continue
            score = color.red() + color.green() + color.blue()
            if best is None or score > best[0]:
                best = (score, color.name())
    return best[1] if best is not None else None


def image_has_color(image, color_name, tolerance=0):
    target = QColor(color_name)
    for y in range(image.height()):
        for x in range(image.width()):
            color = QColor(image.pixel(x, y))
            if (
                abs(color.red() - target.red()) <= tolerance
                and abs(color.green() - target.green()) <= tolerance
                and abs(color.blue() - target.blue()) <= tolerance
            ):
                return True
    return False


def pixmap_sample_color(pixmap):
    if pixmap is None or pixmap.isNull():
        return None
    return image_sample_color(pixmap.toImage())


def render_widget(widget, background="#ffffff"):
    """按控件 DPR 离屏渲染，避免直接 grab 时透明背景合成成黑色。"""
    dpr = widget.devicePixelRatioF()
    pixmap = QPixmap(
        int(round(widget.width() * dpr)), int(round(widget.height() * dpr))
    )
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(QColor(background))
    widget.render(pixmap)
    return pixmap.toImage()


def blend_over_white(color):
    """把带透明度的 token 合成为白底上的实际颜色。"""
    alpha = color.alphaF()
    return QColor(
        int(round(color.red() * alpha + 255 * (1 - alpha))),
        int(round(color.green() * alpha + 255 * (1 - alpha))),
        int(round(color.blue() * alpha + 255 * (1 - alpha))),
    )


def table_cell_color(image, table, row, column=0, offset=40):
    """取表格某个单元格内的实际像素颜色，用于校验底色是否画出来。"""
    dpr = image.devicePixelRatio() or 1.0
    x = int((sum(table.columnWidth(c) for c in range(column)) + offset) * dpr)
    y = int(
        (table.horizontalHeader().height()
         + table.rowViewportPosition(row)
         + table.rowHeight(row) // 2) * dpr
    )
    return QColor(image.pixel(x, y))


def icon_sample_color(icon, size=16):
    if icon is None or icon.isNull():
        return None
    return image_sample_color(icon.pixmap(QSize(size, size)).toImage())


def get_dwm_corner_preference(widget):
    if sys.platform != "win32":
        return None
    try:
        if sys.getwindowsversion().build < 22000:
            return None
        from ctypes import byref, c_int, sizeof, windll

        hwnd = widget.winId().__int__()
        if not hwnd:
            return None
        preference = c_int(-1)
        result = windll.dwmapi.DwmGetWindowAttribute(
            hwnd,
            33,
            byref(preference),
            sizeof(preference),
        )
        if result != 0:
            return None
        return preference.value
    except Exception:  # noqa: BLE001
        return None


def wait_for_show_animation(app, widget, timeout_ms=2000, settle_ms=120):
    deadline = time.monotonic() + timeout_ms / 1000.0
    while widget.is_show_animating() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    if settle_ms > 0:
        time.sleep(settle_ms / 1000.0)
    app.processEvents()


def build_widgets():
    """构造一批代表性组件，返回 (实例字典, 失败信息列表)"""
    import xsideui as x

    factories = {
        "XLabel": lambda: x.XLabel("smoke"),
        "XDivider": x.XDivider,
        "XTextDivider": lambda: x.XTextDivider("smoke"),
        "XCard": x.XCard,
        "XHeaderCard": lambda: x.XHeaderCard("smoke"),
        "XGroupCard": lambda: x.XGroupCard("smoke"),
        "XGroupBox": lambda: x.XGroupBox("smoke"),
        "XListWidget": lambda: x.XListWidget(
            empty_text="smoke-empty", empty_subtext="smoke-sub", empty_icon=None
        ),
        "XListView": x.XListView,
        "XImage": x.XImage,
        "XTextEdit": x.XTextEdit,
        "XCodeBlock": x.XCodeBlock,
        "XRadioButton": lambda: x.XRadioButton("smoke"),
        "XCheckBox": lambda: x.XCheckBox("smoke"),
        "XSlider": x.XSlider,
        "XSpinBox": x.XSpinBox,
        "XDoubleSpinBox": x.XDoubleSpinBox,
        "XSwitch": x.XSwitch,
        "XProgressBar": x.XProgressBar,
        "XCircleProgress": x.XCircleProgress,
        "XLineEdit": lambda: x.XLineEdit(clearable=True),
        "XPushButton": lambda: x.XPushButton("smoke"),
        "XPushButtonGroup": x.XPushButtonGroup,
        "XPushButtonDropdown": lambda: x.XPushButtonDropdown("smoke"),
        "XMenu": x.XMenu,
        "XTabWidget": x.XTabWidget,
        "XComboBox": x.XComboBox,
        "XTableWidget": lambda: x.XTableWidget(row_hover=True),
        "XPagination": lambda: x.XPagination(total=50),
        "XTimeEdit": x.XTimeEdit,
        "XDateEdit": x.XDateEdit,
        "XDateTimeEdit": x.XDateTimeEdit,
        "XNavSimple": x.XNavSimple,
        "XNavTree": x.XNavTree,
        "XCarousel": x.XCarousel,
        "XUpload": x.XUpload,
        "XCollapse": lambda: x.XCollapse("smoke"),
        "XCollapseGroup": x.XCollapseGroup,
        "XScrollArea": x.XScrollArea,
        "XNotif": lambda: x.XNotif("smoke", duration=0, animated=False),
    }

    made = {}
    failures = []
    for name, factory in factories.items():
        try:
            made[name] = factory()
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    return made, failures


SELECTOR = re.compile(r"([A-Z][A-Za-z0-9_]*)#([A-Za-z0-9_-]+)")


def audit_qss_selectors(stylesheet, failures):
    """检查 QSS 的 `类型#objectName` 选择器是否与实际控件类型匹配"""
    from xsideui.utils import qt_compat

    by_name = {}
    for widget in QApplication.allWidgets():
        name = widget.objectName()
        if name:
            by_name.setdefault(name, []).append(widget)

    seen = set()
    for cls_name, obj_name in SELECTOR.findall(stylesheet):
        key = (cls_name, obj_name)
        if key in seen:
            continue
        seen.add(key)

        instances = by_name.get(obj_name)
        if not instances:
            continue

        cls = getattr(qt_compat, cls_name, None)
        if cls is None:
            continue

        if not any(isinstance(widget, cls) for widget in instances):
            actual = ", ".join(sorted({type(widget).__name__ for widget in instances}))
            failures.append(
                f"QSS 选择器类型不匹配: {cls_name}#{obj_name}（实际控件: {actual}）"
            )


def main():
    app = QApplication.instance() or QApplication([])

    from xsideui import (
        XI18N,
        XCheckBox,
        XColor,
        XComboBox,
        XDialog,
        XFlowLayout,
        XIcon,
        XImage,
        XInputStatus,
        XLabel,
        XRadioButton,
        XSize,
        XSwitch,
        IconName,
        theme_manager,
    )
    from xsideui.theme.qss_loader import qss_loader

    failures = []
    theme_manager.initialize()
    original_theme = theme_manager.theme_name
    theme_manager.set_theme("light", animate=False)

    # P0-1: 字体数据库跨版本调用
    try:
        families = get_font_families()
        if not isinstance(families, list):
            failures.append(f"get_font_families() 返回类型异常: {type(families)!r}")
        if theme_manager.get_font() is None:
            failures.append("theme_manager.get_font() 返回 None")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"font: {type(exc).__name__}: {exc}")

    # P0-3: 主题样式与变量替换
    stylesheets = {}
    for name in ("light", "dark"):
        theme = theme_manager.registry.get_theme(name)
        if theme is None:
            failures.append(f"缺少内置主题: {name}")
            continue
        try:
            qss_loader.invalidate_theme(name)
            stylesheet = qss_loader.load_theme_stylesheet(theme)
            stylesheets[name] = stylesheet
            leftovers = sorted(set(PLACEHOLDER.findall(stylesheet)))
            if leftovers:
                failures.append(f"{name} 样式表存在未替换变量: {leftovers}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name} 样式表: {type(exc).__name__}: {exc}")

    try:
        from xsideui.theme.qss_loader import QSSLoader

        if QSSLoader._normalize_token_name("fill.selectedHover") != "fill_selected_hover":
            failures.append("QSS token normalization failed for camelCase")
        if theme_manager.semantic_color("fill.selectedHover") != theme_manager.semantic.get("fill.selected_hover"):
            failures.append("theme_manager.semantic_color() camelCase lookup failed")
        if theme_manager.component_token("button", "paddingX") != "16px":
            failures.append("theme_manager.component_token() lookup failed")
        hover_qcolor = theme_manager.semantic_qcolor("fill.hover")
        if hover_qcolor is None or hover_qcolor.alpha() <= 0:
            failures.append("semantic_qcolor() failed for rgba token")
        for family in ("primary", "success", "warning", "error", "info", "neutral"):
            if len(theme_manager.palette.get(family, [])) != 10:
                failures.append(f"palette {family} should contain 10 steps")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"theme tokens: {type(exc).__name__}: {exc}")

    try:
        legacy_alpha = re.compile(
            r"\{(?:primary|secondary|tertiary|success|warning|danger|fill|text_1)_alpha_\d+\}"
        )
        legacy_background = re.compile(
            r"background(?:-color)?\s*:\s*\{(?:bg_elevated|fill_subtle|fill_neutral|fill_disabled)\}"
        )
        for qss_path in (ROOT / "src" / "xsideui" / "theme" / "qss").glob("*.qss"):
            source = qss_path.read_text(encoding="utf-8")
            if legacy_alpha.search(source):
                failures.append(f"{qss_path.name} still uses legacy alpha tokens")
            if legacy_background.search(source):
                failures.append(f"{qss_path.name} still uses legacy background tokens")
            if re.search(r"#[0-9a-fA-F]{6}", source):
                failures.append(f"{qss_path.name} still contains hard-coded colors")

        background_rules = {
            "title_bar.qss": r"QFrame#xtitlebar\s*\{.*?background-color:\s*\{bg_canvas\};",
            "navtree.qss": r"QTreeWidget#xnavtree\s*\{.*?background:\s*\{bg_canvas\};",
            "navbar.qss": r"QWidget#xnavsimple\s+QFrame#container\s*\{.*?background-color:\s*\{bg_canvas\};",
            "widget.qss": r"QFrame#XWidgetContent\s*\{.*?background-color:\s*\{bg_surface\};",
            "tabwidget.qss": r"QTabWidget#xtabwidget::pane\s*\{.*?background-color:\s*\{bg_surface\};",
            "dialog.qss": r"QDialog#xdialog\s+QFrame#xtitlebar\s*\{.*?background:\s*transparent;",
        }
        qss_dir = ROOT / "src" / "xsideui" / "theme" / "qss"
        for filename, pattern in background_rules.items():
            source = (qss_dir / filename).read_text(encoding="utf-8")
            if not re.search(pattern, source, re.S):
                failures.append(f"{filename} missing expected background layer rule")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"QSS token audit: {type(exc).__name__}: {exc}")

    try:
        custom = {
            "name": "smoke-cache-theme",
            "display_name": "Smoke Cache",
            "seed": {"primary": "#7c4dff"},
        }
        theme_manager.register_custom_theme(custom)
        first = qss_loader.load_theme_stylesheet(theme_manager.registry.get_theme("smoke-cache-theme"))
        custom["semantic"] = {"fill.selected": "#123456"}
        custom["components"] = {"button": {"height": "44px"}}
        theme_manager.register_custom_theme(custom)
        second = qss_loader.load_theme_stylesheet(theme_manager.registry.get_theme("smoke-cache-theme"))
        if "#123456" not in second:
            failures.append("QSS cache did not invalidate after semantic token change")
        if "min-height: 44px" not in second:
            failures.append("component token override was not applied to QSS")
        if first == second:
            failures.append("custom theme QSS should differ after token change")
        theme_manager.unregister_theme("smoke-cache-theme")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"custom theme cache: {type(exc).__name__}: {exc}")

    try:
        from xsideui.utils.border import input_state_color

        class _InputStateProbe:
            def __init__(self, enabled=True, focus=False, hover=False):
                self._enabled = enabled
                self._focus = focus
                self._hover = hover

            def isEnabled(self):
                return self._enabled

            def hasFocus(self):
                return self._focus

            def underMouse(self):
                return self._hover

        expected = (
            ((True, False, False), "border.default"),
            ((True, False, True), "border.hover"),
            ((True, True, False), "border.focus"),
            ((False, False, False), "border.disabled"),
        )
        for state, token in expected:
            actual = input_state_color(_InputStateProbe(*state))
            wanted = theme_manager.semantic_color(token)
            if actual != wanted:
                failures.append(
                    f"input_state_color{state} = {actual}, expected {token}={wanted}"
                )
    except Exception as exc:  # noqa: BLE001
        failures.append(f"input_state_color: {type(exc).__name__}: {exc}")

    try:
        import json
        import xsideui as x

        if hasattr(theme_manager, "colors"):
            failures.append("theme_manager.colors should be removed in 2.0")
        if hasattr(x, "ThemeColors"):
            failures.append("ThemeColors should be removed in 2.0")
        expected_bg = {
            "light": ("#f2f3f5", "#ffffff"),
            "dark": ("#141414", "#1f1f1f"),
        }
        expected_seed = {
            "light": {
                "primary": "#1677ff",
                "success": "#67c23a",
                "warning": "#e6a23c",
                "danger": "#f56c6c",
                "info": "#909399",
                "link": "#1677ff",
            },
            "dark": {
                "primary": "#4c8dff",
                "success": "#4b8f4b",
                "warning": "#b88230",
                "danger": "#c24a4a",
                "info": "#909399",
                "link": "#4c8dff",
            },
        }
        expected_text = {
            "light": {
                "text.primary": "#484B4F",
                "text.secondary": "#606266",
                "text.tertiary": "#909399",
                "text.disabled": "#c0c4cc",
            },
            "dark": {
                "text.primary": "#A8ABB2",
                "text.secondary": "#a3a6ad",
                "text.tertiary": "#8d9095",
                "text.disabled": "#6c6e72",
            },
        }
        expected_icon = {
            "light": {
                "icon.default": "#484B4F",
                "icon.secondary": "#606266",
                "icon.tertiary": "#909399",
                "icon.disabled": "#c0c4cc",
                "icon.active": "#1677ff",
            },
            "dark": {
                "icon.default": "#A8ABB2",
                "icon.secondary": "#a3a6ad",
                "icon.tertiary": "#8d9095",
                "icon.disabled": "#6c6e72",
                "icon.active": "#4c8dff",
            },
        }
        expected_palette_base = {
            "light": {
                "primary": "#1677ff",
                "success": "#67c23a",
                "warning": "#e6a23c",
                "error": "#f56c6c",
                "info": "#909399",
            },
            "dark": {
                "primary": "#4c8dff",
                "success": "#4b8f4b",
                "warning": "#b88230",
                "error": "#c24a4a",
                "info": "#909399",
            },
        }
        for theme_name in ("light", "dark"):
            raw = json.loads((ROOT / "src" / "xsideui" / "theme" / "color_json" / f"{theme_name}.json").read_text(encoding="utf-8"))
            if "colors" in raw:
                failures.append(f"{theme_name}.json still contains legacy colors")
            if not raw.get("seed"):
                failures.append(f"{theme_name}.json missing seed")
            semantic = raw.get("semantic", {})
            canvas, surface = expected_bg[theme_name]
            if semantic.get("bg.canvas") != canvas:
                failures.append(f"{theme_name}.json bg.canvas should be {canvas}")
            if semantic.get("bg.surface") != surface:
                failures.append(f"{theme_name}.json bg.surface should be {surface}")
            for key, value in expected_seed[theme_name].items():
                if raw.get("seed", {}).get(key) != value:
                    failures.append(f"{theme_name}.json seed.{key} should be {value}")
            for key, value in expected_text[theme_name].items():
                if semantic.get(key) != value:
                    failures.append(f"{theme_name}.json {key} should be {value}")
            for key, value in expected_icon[theme_name].items():
                if semantic.get(key) != value:
                    failures.append(f"{theme_name}.json {key} should be {value}")

            palette = raw.get("palette", {})
            for family, base in expected_palette_base[theme_name].items():
                colors = palette.get(family, [])
                if len(colors) != 10:
                    failures.append(f"{theme_name}.json palette.{family} should contain 10 steps")
                elif colors[5] != base:
                    failures.append(f"{theme_name}.json palette.{family}[6] should be {base}")
            for value in palette.get("info", []):
                channels = [int(value[i:i + 2], 16) for i in (1, 3, 5)]
                if max(channels) - min(channels) > 12:
                    failures.append(f"{theme_name}.json info palette should stay neutral: {value}")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"2.0 theme contract: {type(exc).__name__}: {exc}")

    # P0 性能优化回归：颜色查找归一化表必须随主题切换正确失效
    try:
        theme_manager.set_theme("light", animate=False)
        light_primary = theme_manager.color("primary")
        theme_manager.set_theme("dark", animate=False)
        dark_primary = theme_manager.color("primary")
        if light_primary == dark_primary:
            failures.append("color('primary') should change after theme switch")
        if theme_manager.color("text.primary") != theme_manager.semantic_color("text.primary"):
            failures.append("color() and semantic_color() should agree on text.primary")
        if theme_manager.color("text.primary") != theme_manager.semantic.get("text.primary"):
            failures.append("color('text.primary') mismatch after dark switch")
        if theme_manager.color("textPrimary") != theme_manager.color("text.primary"):
            failures.append("color() camelCase normalization broken")
        if theme_manager.color("secondary") != theme_manager.color("text.secondary"):
            failures.append("color('secondary') alias broken")
        theme_manager.set_theme("light", animate=False)
        if theme_manager.color("primary") != light_primary:
            failures.append("color cache not invalidated when switching back to light")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"theme color lookup: {type(exc).__name__}: {exc}")

    # P1 回归：按钮 QSS 按实际使用组合裁剪
    try:
        from xsideui.theme.qss_loader import qss_loader

        theme = theme_manager._current_theme
        full_qss = qss_loader.load_theme_stylesheet(theme)
        pruned_qss = qss_loader.load_theme_stylesheet(theme, frozenset({("solid", "primary")}))
        if 'QPushButton#xpushbutton[color="danger"]' in pruned_qss:
            failures.append("pruned button QSS should drop unused color rules")
        if len(pruned_qss) >= len(full_qss):
            failures.append("pruned button QSS should be smaller than full QSS")
        all_combos = frozenset(
            (v, c)
            for v in ("solid", "outlined", "filled", "text", "link")
            for c in ("primary", "success", "warning", "danger", "secondary", "tertiary")
        )
        full_combo_qss = qss_loader.load_theme_stylesheet(theme, all_combos)
        if 'QPushButton#xpushbutton[color="danger"][variant="outlined"]' not in full_combo_qss:
            failures.append("full-combo button QSS should contain all variant/color rules")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"button QSS pruning: {type(exc).__name__}: {exc}")


    # P2 回归：主题切换动画开关与成本阈值
    try:
        anim_host = QWidget()
        anim_host.resize(300, 200)
        anim_host.show()
        app.processEvents()
        old_enabled = theme_manager.animation_enabled
        old_pixels = theme_manager.animation_max_pixels
        theme_manager.set_animation_enabled(False)
        if theme_manager._should_animate(anim_host):
            failures.append("animation_enabled=False should disable theme animation")
        theme_manager.set_animation_enabled(True)
        if not theme_manager._should_animate(anim_host):
            failures.append("small window should allow theme animation")
        theme_manager.animation_max_pixels = 1
        if theme_manager._should_animate(anim_host):
            failures.append("animation_max_pixels should cap theme animation")
        theme_manager.animation_max_pixels = old_pixels
        theme_manager.set_animation_enabled(old_enabled)
        anim_host.hide()
        anim_host.deleteLater()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"theme animation settings: {type(exc).__name__}: {exc}")

    # P0-2: Signal(str).emit() 必须带参数
    try:
        info_seed = theme_manager.seed.get("info")
        info_palette = list(theme_manager.palette.get("info", []))
        theme_manager.set_primary_colors(
            {theme_manager.theme_name: theme_manager.color("primary")}
        )
        if theme_manager.seed.get("info") != info_seed:
            failures.append("set_primary_colors should not change info seed")
        if list(theme_manager.palette.get("info", [])) != info_palette:
            failures.append("set_primary_colors should not rebuild info palette")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"set_primary_colors: {type(exc).__name__}: {exc}")

    try:
        scrollbar = QScrollBar(Qt.Vertical)
        scrollbar.setRange(0, 100)
        scrollbar.setPageStep(10)
        scrollbar.setFixedSize(6, 200)
        scrollbar.show()
        app.processEvents()
        image = scrollbar.grab().toImage()
        center_alpha = image.pixelColor(3, 1).alpha()
        corner_alpha = image.pixelColor(0, 1).alpha()
        if center_alpha <= 0 or corner_alpha >= center_alpha:
            failures.append(
                f"全局滚动条手柄圆角未生效: corner={corner_alpha}, center={center_alpha}"
            )
        scrollbar.close()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"scrollbar: {type(exc).__name__}: {exc}")

    try:
        from xsideui.utils.qt_compat import QColor, QPainter, QPixmap, QRectF
        from xsideui.utils.border import draw_rounded_border

        for width, height, surface_w, surface_h in (
            (122, 40, 152, 50),
            (121, 40, 151, 50),
            (120, 41, 150, 51),
            (160, 33, 200, 41),
            (340, 34, 425, 42),
        ):
            border_pixmap = QPixmap(surface_w, surface_h)
            border_pixmap.setDevicePixelRatio(1.25)
            border_pixmap.fill(QColor("white"))
            border_painter = QPainter(border_pixmap)
            draw_rounded_border(
                border_painter, QRectF(0, 0, width, height), 6, QColor("#ff0000"),
                width_logical=1.0,
            )
            border_painter.end()
            border_image = border_pixmap.toImage()
            right_pixel = border_image.pixelColor(
                border_image.width() - 1, border_image.height() // 2
            )
            bottom_pixel = border_image.pixelColor(
                border_image.width() // 2, border_image.height() - 1
            )
            if min(right_pixel.red(), bottom_pixel.red()) < 200 or max(
                right_pixel.green(), bottom_pixel.green()
            ) > 100:
                failures.append(
                    f"边框在 1.25 DPR 下未完整显示: {width}x{height}"
                )
    except Exception as exc:  # noqa: BLE001
        failures.append(f"border DPR: {type(exc).__name__}: {exc}")

    # 内置翻译
    try:
        XI18N.set_language("zh_CN")
        if XI18N.x_tr("Empty Data") == "Empty Data":
            failures.append("i18n: Empty Data 未从 langs/zh_CN.qm 翻译")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"i18n: {type(exc).__name__}: {exc}")

    widgets, build_failures = build_widgets()
    failures.extend(build_failures)

    try:
        background_widgets = (
            "XLineEdit", "XComboBox", "XTextEdit", "XCodeBlock",
            "XDateEdit", "XTimeEdit", "XDateTimeEdit",
            "XSpinBox", "XDoubleSpinBox", "XListView", "XListWidget",
            "XTableWidget", "XCard", "XHeaderCard", "XGroupCard",
            "XCollapse", "XGroupBox", "XUpload",
        )
        for name in background_widgets:
            widget = widgets.get(name)
            if widget is None:
                continue
            if not hasattr(widget, "set_background"):
                failures.append(f"{name} missing set_background()")
                continue
            widget.set_background("transparent")
            if widget.background() != "transparent":
                failures.append(f"{name} background() transparent mismatch")
            widget.set_background(None)
            if widget.background() is not None:
                failures.append(f"{name} background() reset mismatch")

        from xsideui import XWidget
        win = XWidget(title="background-api", show_animation=False, content_background="surface")
        if win.content_background() != "surface":
            failures.append("XWidget content_background() mismatch")
        win.set_content_background("canvas")
        if win.content_background() != "canvas":
            failures.append("XWidget set_content_background() mismatch")
        win.set_content_background(None)
        win.close()
        app.processEvents()

        le = widgets.get("XLineEdit")
        if le is not None:
            le.set_background("#123456")
            if le.property("bgMode") != "custom":
                failures.append("custom background property mismatch")
            if "#123456" not in le.styleSheet():
                failures.append("custom background stylesheet mismatch")
            le.set_background(None)
            if le.styleSheet():
                failures.append("custom background should restore original stylesheet")

        from xsideui import XMenu, XMessageBox, XNotif, XPopover
        extras = (
            ("XDialog", lambda: XDialog(title="bg", logo=None, background="canvas")),
            ("XMenu", lambda: XMenu(background="canvas")),
            ("XPopover", lambda: XPopover(background="canvas")),
            ("XNotif", lambda: XNotif("bg", duration=0, animated=False, background="canvas")),
            ("XMessageBox", lambda: XMessageBox(text="bg", background="canvas")),
        )
        for name, factory in extras:
            widget = factory()
            if widget.background() != "canvas":
                failures.append(f"{name} background parameter mismatch")
            widget.set_background(None)
            widget.close()
            app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"background API: {type(exc).__name__}: {exc}")

    # 组件行为回归
    try:
        from xsideui import IconName

        list_widget = widgets.get("XListWidget")
        if list_widget is not None:
            if list_widget.empty_text() != "smoke-empty":
                failures.append("XListWidget.empty_text() 返回值不正确")
            if list_widget.empty_subtext() != "smoke-sub":
                failures.append("XListWidget.empty_subtext() 返回值不正确")
            if not list_widget._empty_icon.isHidden():
                failures.append("XListWidget 空图标传 None 时应隐藏")
            list_widget.set_empty_texts("changed", "sub").set_show_border(True)
            if list_widget._empty_title_label.text() != "changed":
                failures.append("XListWidget 空状态主文字未更新")
            if list_widget._empty_sub_label.isHidden():
                failures.append("XListWidget 空状态副文字应可见")
            list_widget.set_empty_icon(IconName.SEARCH)
            if list_widget._empty_icon.isHidden():
                failures.append("XListWidget 设置空图标后应可见")
            if list_widget._empty_widget.isHidden():
                failures.append("XListWidget 空状态应为可见")
            list_widget.addItems(["a"])
            app.processEvents()
            if not list_widget._empty_widget.isHidden():
                failures.append("XListWidget 添加数据后空状态应隐藏")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XListWidget: {type(exc).__name__}: {exc}")

    try:
        nav_tree = widgets.get("XNavTree")
        if nav_tree is not None:
            nav_items = [
                {
                    "id": "root",
                    "text": "Root",
                    "children": [{"id": "child", "text": "Child", "badge": "3"}],
                },
                {
                    "id": "group",
                    "text": "Group",
                    "children": [{"id": "leaf", "text": "Leaf", "status": "danger"}],
                },
                {"id": "disabled", "text": "Disabled", "disabled": True},
                {
                    "id": "target",
                    "text": "Target",
                    "navigable": True,
                    "children": [{"id": "nested", "text": "Nested"}],
                },
            ]
            changed_ids = []
            nav_tree.changed.connect(changed_ids.append)
            nav_tree.add_item_batch(nav_items)
            if nav_tree.item_by_id("child") is None:
                failures.append("XNavTree.item_by_id() 未返回节点")
            nav_tree._activate_item(nav_tree.item_by_id("child"))
            if nav_tree.current_id() != "child" or changed_ids[-1:] != ["child"]:
                failures.append("XNavTree 叶子节点激活失败")
            parent = nav_tree.item_by_id("group")
            expanded_before = parent.isExpanded()
            nav_tree._activate_item(parent)
            if parent.isExpanded() == expanded_before:
                failures.append("XNavTree 非导航父节点未切换展开状态")
            if nav_tree.current_id() != "child":
                failures.append("XNavTree 分组点击不应改变当前导航项")
            nav_tree._activate_item(nav_tree.item_by_id("target"))
            if nav_tree.current_id() != "target":
                failures.append("XNavTree 可导航父节点激活失败")
            nav_tree.set_badge("child", "99").set_status("child", "success")
            nav_tree.set_item_visible("disabled", False)
            nav_tree.set_item_enabled("disabled", True)
            nav_tree.filter_text("Nested")
            if nav_tree.item_by_id("root").isHidden() is False:
                failures.append("XNavTree 过滤未隐藏不匹配节点")
            if nav_tree.item_by_id("target").isHidden():
                failures.append("XNavTree 过滤隐藏了匹配节点父级")
            nav_tree.filter_text("no-such-item")
            if nav_tree._empty_widget.isHidden():
                failures.append("XNavTree 过滤无结果时未显示空状态")
            nav_tree.set_empty_text("empty")
            if nav_tree._empty_label.text() != "empty":
                failures.append("XNavTree.set_empty_text() 未更新空状态文字")
            nav_tree.clear_filter()
            if nav_tree.item_by_id("root").isHidden():
                failures.append("XNavTree 清除过滤后未恢复节点")
            nav_tree.set_item_visible("disabled", True).set_current_id("leaf")
            state = nav_tree.save_state()
            nav_tree.add_item_batch(nav_items, preserve_state=True)
            if nav_tree.current_id() != state.get("current"):
                failures.append("XNavTree 批量刷新未保留当前项")
            nav_tree.update_item("child", text="Changed", badge=None)
            if nav_tree.item_by_id("child").text(0) != "Changed":
                failures.append("XNavTree.update_item() 未更新文本")
            nav_tree.remove_item("disabled")
            if nav_tree.item_by_id("disabled") is not None:
                failures.append("XNavTree.remove_item() 未删除节点")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XNavTree: {type(exc).__name__}: {exc}")

    # XNavTree: 收起含选中项的分组后不应被 _restore_active_selection 重新展开
    try:
        from xsideui import XNavTree

        def _nav_click(tree, item, arrow=False):
            rect = tree.visualItemRect(item)
            if arrow:
                pos = QPointF(rect.right() - 12, rect.center().y())
            else:
                pos = QPointF(rect.left() + min(rect.width() * 0.55, rect.width() - 40),
                              rect.center().y())
            for etype, buttons in ((QEvent.MouseButtonPress, Qt.LeftButton),
                                   (QEvent.MouseButtonRelease, Qt.NoButton)):
                ev = QMouseEvent(etype, pos, pos, Qt.LeftButton, buttons, Qt.NoModifier)
                app.sendEvent(tree.viewport(), ev)
            app.processEvents()

        def _nav_make_tree():
            tree = XNavTree()
            tree.resize(300, 150)
            items = [{"id": f"top{i}", "text": f"Top {i}"} for i in range(12)]
            items.append({
                "id": "g", "text": "Group",
                "children": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}],
            })
            items.append({"id": "other", "text": "Other"})
            tree.add_item_batch(items)
            tree.show()
            app.processEvents()
            tree._activate_item(tree.item_by_id("a"))
            app.processEvents()
            return tree

        for mode in ("arrow", "text"):
            tree = _nav_make_tree()
            group = tree.item_by_id("g")
            active = tree.item_by_id("a")
            changed_ids = []
            tree.changed.connect(changed_ids.append)
            _nav_click(tree, group, arrow=(mode == "arrow"))
            if group.isExpanded():
                failures.append(f"XNavTree({mode}): 收起分组后不应被重新展开")
            if not active.isSelected() or group.isSelected():
                failures.append(f"XNavTree({mode}): 收起后选中高亮应只保留当前导航项")
            if [i.text(0) for i in tree.selectedItems()] != ["A"]:
                failures.append(f"XNavTree({mode}): 收起后 selectedItems 应只剩当前导航项")
            if tree.current_id() != "a" or changed_ids:
                failures.append(f"XNavTree({mode}): 收起分组不应改变 current_id 或发出 changed")
            # 再次点击分组文字展开：祖先全展开时 setCurrentItem 恢复并定位到当前项
            _nav_click(tree, group, arrow=False)
            if not group.isExpanded() or tree.currentItem() is not active:
                failures.append(f"XNavTree({mode}): 展开后应恢复 currentItem 到当前导航项")
            if tree.verticalScrollBar().value() <= 0:
                failures.append(f"XNavTree({mode}): 展开后应滚动定位到当前导航项")
            # 收起分组后点击其他可导航项：正常切换并发出 changed
            _nav_click(tree, group, arrow=True)
            changed_ids.clear()
            other = tree.item_by_id("other")
            _nav_click(tree, other)
            if tree.current_id() != "other" or changed_ids != ["other"]:
                failures.append(f"XNavTree({mode}): 收起后点击其他导航项应正常切换")
            if not other.isSelected() or group.isExpanded():
                failures.append(f"XNavTree({mode}): 切换后分组应保持收起且新项被选中")
            tree.close()
            tree.deleteLater()
            app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XNavTree collapse: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XListItemRole, XListBadge
        from xsideui.utils.qt_compat import QStandardItemModel, QStandardItem

        list_view = widgets.get("XListView")
        if list_view is not None:
            list_view.set_show_border(False)
            list_view.set_alternating_row_colors(True)
            list_view.set_item_spacing(4)
            list_view.set_separator_visible(True)
            list_view.set_row_heights(single=52, subtitle=70, description=88)
            list_view.resize(320, 320)
            list_view.show()
            app.processEvents()

            model = QStandardItemModel()
            single = QStandardItem("single")
            double = QStandardItem("double")
            triple = QStandardItem("triple")
            custom = QStandardItem("custom")
            double.setData("subtitle", XListItemRole.SUBTITLE)
            triple.setData("subtitle", XListItemRole.SUBTITLE)
            triple.setData("description", XListItemRole.DESCRIPTION)
            custom.setData("subtitle", XListItemRole.SUBTITLE)
            custom.setData("description", XListItemRole.DESCRIPTION)
            custom.setData(QSize(0, 96), Qt.SizeHintRole)
            double.setData(
                [XListBadge("script", XColor.PRIMARY), XListBadge("updated", "#13c2c2")],
                XListItemRole.BADGES,
            )
            triple.setData("pin", XListItemRole.TRAILING_ICON)
            for item in (single, double, triple, custom):
                item.setEditable(False)
                model.appendRow(item)
            list_view.setModel(model)
            app.processEvents()
            heights = [
                list_view.visualRect(model.index(i, 0)).height()
                for i in range(model.rowCount())
            ]
            if heights != [52, 70, 88, 96]:
                failures.append(f"XListView 行高不正确: {heights}")
            if list_view._empty_widget.isHidden() is False:
                failures.append("XListView 有数据时空状态不应显示")
            list_view.grab()
            list_view.setModel(None)
            app.processEvents()
            if list_view._empty_widget.isHidden():
                failures.append("XListView 无模型时空状态应显示")
            list_view.set_empty_texts("empty", "sub")
            if list_view.empty_text() != "empty" or list_view.empty_subtext() != "sub":
                failures.append("XListView 空状态文字未更新")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XListView: {type(exc).__name__}: {exc}")

    try:
        table = widgets.get("XTableWidget")
        if table is not None:
            if table._empty_widget.isHidden():
                failures.append("XTableWidget empty state should be visible")

            table.set_headers(["A", "B", "C"])
            if table.columnCount() != 3:
                failures.append("XTableWidget headers should create columns")

            table.setRowCount(1)
            app.processEvents()
            if not table._empty_widget.isHidden():
                failures.append("XTableWidget empty state should hide with rows")

            table.resize(300, 150)
            table.show()
            app.processEvents()
            move_ev = QMouseEvent(
                QEvent.MouseMove, QPointF(10, 10), QPointF(10, 10),
                Qt.NoButton, Qt.NoButton, Qt.NoModifier,
            )
            table.eventFilter(table.viewport(), move_ev)
            no_hover = type(table)(hover_mode="none")
            if no_hover._hover_mode != "none":
                failures.append("XTableWidget(hover_mode='none') should not track hover")
            no_hover.deleteLater()
            table._set_hover_row(0, force=True)
            app.processEvents()
            if table._hover_row != 0:
                failures.append("XTableWidget row hover should track row 0")
            table.selectRow(0)
            app.processEvents()
            if table._row_fill_color(0, True) != theme_manager.semantic_qcolor("fill.row_selected"):
                failures.append("XTableWidget selected row should not stack hover color")
            table.set_select_mode("cell")
            if table.selectionBehavior() != QAbstractItemView.SelectItems:
                failures.append("XTableWidget cell select mode should use SelectItems")
            table.set_select_mode("row")
            if table.selectionBehavior() != QAbstractItemView.SelectRows:
                failures.append("XTableWidget row select mode should use SelectRows")
            table.set_hover_mode("cell")
            if table._hover_mode != "cell":
                failures.append("XTableWidget cell hover mode should be applied")
            table.set_hover_mode("row")

            # 像素级回归：高版本 PySide6 曾因绘制路径差异导致底色整行/整列丢失
            table.setRowCount(3)
            table.selectRow(1)
            app.processEvents()
            table._set_hover_row(0, force=True)
            image = render_widget(table)
            selected_color = theme_manager.semantic_qcolor("fill.row_selected")
            hover_color = blend_over_white(theme_manager.semantic_qcolor("fill.hover"))
            if table_cell_color(image, table, 1) != selected_color:
                failures.append("XTableWidget 选中行底色未绘制")
            if table_cell_color(image, table, 0) != hover_color:
                failures.append("XTableWidget 悬停行底色未绘制")

            table.set_select_mode("cell")
            table.setCurrentCell(0, 0)
            app.processEvents()
            image = render_widget(table)
            if table_cell_color(image, table, 0, 0) != selected_color:
                failures.append("XTableWidget 单元格选中底色未绘制")
            if table_cell_color(image, table, 0, 1) == selected_color:
                failures.append("XTableWidget 单元格选中不应铺满整行")
            table.set_select_mode("row")
            table.hide()

            table.setRowCount(0)
            app.processEvents()
            if table._empty_widget.isHidden():
                failures.append("XTableWidget empty state should restore")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XTableWidget: {type(exc).__name__}: {exc}")

    try:
        carousel = x.XCarousel(interval=60000, min_height=120)
        carousel.resize(320, 200)
        carousel.show()
        app.processEvents()
        for _ in range(2):
            carousel.add_image_page(QPixmap(8, 8))
        app.processEvents()

        if carousel.get_page_count() != 2:
            failures.append("XCarousel should contain 2 pages")
        if carousel.indicator_layout.count() != 2:
            failures.append("XCarousel indicator count should match pages")

        if carousel.set_current_page(99):
            failures.append("XCarousel out-of-range index should return False")
        if carousel.get_current_page() != 0:
            failures.append("XCarousel out-of-range index should not change page")
        if carousel.set_current_page(0):
            failures.append("XCarousel same-page switch should return False")

        if not carousel.set_current_page(1):
            failures.append("XCarousel valid switch should return True")
        deadline = time.monotonic() + 2.0
        while carousel._is_animating and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        if carousel._is_animating:
            failures.append("XCarousel switch animation did not finish")
        if carousel.get_current_page() != 1:
            failures.append("XCarousel current index not updated after animation")

        dots = [
            carousel.indicator_layout.itemAt(i).widget()
            for i in range(carousel.indicator_layout.count())
        ]
        active = [dot for dot in dots if dot is not None and dot.property("active") == "true"]
        if len(active) != 1:
            failures.append("XCarousel should have exactly one active indicator")
        elif active[0].width() != 24:
            failures.append("XCarousel active indicator width should be 24")
        inactive = [dot for dot in dots if dot is not None and dot is not active[0]]
        if inactive and inactive[0].width() != 8:
            failures.append("XCarousel inactive indicator width should be 8")

        if theme_manager.component_token("carousel", "indicator_width") != "8px":
            failures.append("XCarousel indicator_width token should be exposed")
        if carousel.indicator_layout.spacing() != 8:
            failures.append("XCarousel indicator gap token should apply")
        if carousel.animation_duration != 500:
            failures.append("XCarousel animation_duration token should apply")

        if carousel.indicator_container.y() != carousel.height() - carousel.INDICATOR_HEIGHT:
            failures.append("XCarousel indicator should be pinned to the bottom")

        carousel.set_auto_play(False)
        if carousel.is_auto_playing() or carousel.timer.isActive():
            failures.append("XCarousel should stop timer when auto_play is disabled")
        carousel.set_interval(1234)
        if carousel.interval != 1234:
            failures.append("XCarousel set_interval should update interval")
        carousel.set_auto_play(True)
        if not carousel.timer.isActive():
            failures.append("XCarousel should restart timer when auto_play is enabled")

        carousel.set_current_page(0)
        carousel.resize(360, 220)
        app.processEvents()
        if carousel._is_animating:
            failures.append("XCarousel resize should abort running animation")

        dot = carousel.indicator_layout.itemAt(1).widget()
        center = dot.geometry().center()
        click_pos = QPointF(center.x(), center.y())
        release = QMouseEvent(
            QEvent.MouseButtonRelease, click_pos, click_pos,
            Qt.LeftButton, Qt.LeftButton, Qt.NoModifier,
        )
        app.sendEvent(carousel.indicator_container, release)
        deadline = time.monotonic() + 2.0
        while carousel._is_animating and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        if carousel.get_current_page() != 1:
            failures.append("XCarousel indicator click should switch page")

        # P1：通用页 / 删除 / 清空 / 零时长切换
        page = QWidget()
        if carousel.add_page(page) is not page:
            failures.append("XCarousel add_page should return the widget")
        if carousel.indicator_layout.count() != 3:
            failures.append("XCarousel add_page should append an indicator")
        if not carousel.remove_page(2):
            failures.append("XCarousel remove_page should return True")
        if carousel.get_page_count() != 2 or carousel.indicator_layout.count() != 2:
            failures.append("XCarousel remove_page should drop page and indicator")
        if carousel.remove_page(99):
            failures.append("XCarousel remove_page out-of-range should return False")

        changing = []
        carousel.page_changing.connect(lambda index: changing.append(index))
        carousel.set_animation_duration(0)
        if not carousel.set_current_page(0):
            failures.append("XCarousel zero-duration switch should return True")
        if carousel._is_animating or carousel.get_current_page() != 0:
            failures.append("XCarousel zero-duration switch should apply immediately")
        if changing != [0]:
            failures.append("XCarousel page_changing should emit target index")

        # P3：键盘导航
        carousel.setFocus()
        app.processEvents()
        app.sendEvent(carousel, QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier))
        app.processEvents()
        if carousel.get_current_page() != 1:
            failures.append("XCarousel Right key should move to next page")
        app.sendEvent(carousel, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier))
        app.processEvents()
        if carousel.get_current_page() != 0:
            failures.append("XCarousel Left key should move to previous page")
        app.sendEvent(carousel, QKeyEvent(QEvent.KeyPress, Qt.Key_End, Qt.NoModifier))
        app.processEvents()
        if carousel.get_current_page() != 1:
            failures.append("XCarousel End key should jump to last page")

        carousel.clear()
        if carousel.get_page_count() != 0 or carousel.indicator_layout.count() != 0:
            failures.append("XCarousel clear should remove pages and indicators")
        if carousel.set_current_page(0):
            failures.append("XCarousel empty carousel should not switch")
        carousel.hide()
        carousel.deleteLater()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XCarousel: {type(exc).__name__}: {exc}")

    try:
        lazy_carousel = x.XCarousel(interval=60000, animation_duration=0)
        lazy_carousel.resize(240, 160)
        lazy_carousel.show()
        app.processEvents()
        lazy_pages = [lazy_carousel.add_image_page(QPixmap(8, 8)) for _ in range(3)]
        app.processEvents()
        if not (lazy_pages[0]._loaded and lazy_pages[1]._loaded):
            failures.append("XCarousel should preload current and next page")
        if lazy_pages[2]._loaded:
            failures.append("XCarousel should keep far pages lazy")
        lazy_carousel.set_current_page(2)
        app.processEvents()
        if not lazy_pages[2]._loaded:
            failures.append("XCarousel should load page when switched to")
        lazy_carousel.hide()
        lazy_carousel.deleteLater()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XCarousel lazy: {type(exc).__name__}: {exc}")

    try:
        bad_image = x.XImage("Z:/xsideui-not-exists.png")
        bad_image.resize(60, 40)
        bad_image.show()
        app.processEvents()
        if not bad_image._error:
            failures.append("XImage should report error for missing file")
        bad_image.hide()
        bad_image.show()
        app.processEvents()
        if not bad_image._error:
            failures.append("XImage should keep error state after re-show")
        bad_image.hide()
        bad_image.deleteLater()

        anim_image = x.XImage()
        anim_image.resize(60, 40)
        anim_image.show()
        app.processEvents()
        anim_image.set_source(QPixmap(8, 8))
        anim_image.set_source(QPixmap(10, 10))
        app.processEvents()
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app.processEvents()
        animations = anim_image.findChildren(QVariantAnimation)
        running = [item for item in animations if item.state() == QVariantAnimation.Running]
        if len(running) > 1:
            failures.append("XImage should not run multiple fade animations")
        anim_image.hide()
        anim_image.deleteLater()

        lazy_image = x.XImage(QPixmap(8, 8), lazy=True)
        if lazy_image._check_timer is not None:
            failures.append("XImage lazy image should not poll before being shown")
        lazy_host = QWidget()
        lazy_layout = QVBoxLayout(lazy_host)
        lazy_layout.addWidget(lazy_image)
        lazy_image.set_source(QPixmap(10, 10))
        if lazy_image._check_timer is not None and lazy_image._check_timer.isActive():
            failures.append("XImage hidden lazy image should not poll")
        lazy_host.show()
        app.processEvents()
        if not lazy_image._loaded:
            failures.append("XImage lazy image should load when shown")
        if lazy_image._check_timer is not None and lazy_image._check_timer.isActive():
            failures.append("XImage lazy timer should stop after load")
        lazy_image.hide()
        app.processEvents()
        if lazy_image._check_timer is not None and lazy_image._check_timer.isActive():
            failures.append("XImage lazy timer should stop when hidden")
        lazy_host.hide()
        lazy_host.deleteLater()

        import xsideui.widgets.image as image_module
        image_module.clear_image_cache()
        saved_limit = image_module._IMAGE_CACHE_MAX_BYTES
        image_module._IMAGE_CACHE_MAX_BYTES = 100 * 1000
        try:
            sample = QPixmap(100, 100)
            sample.fill(QColor("#ffffff"))
            for index in range(3):
                image_module._cache_image(f"xsideui-mem:{index}", sample)
            if len(image_module._image_cache) > 2:
                failures.append("XImage cache should evict by total bytes")
            if image_module._image_cache_bytes > image_module._IMAGE_CACHE_MAX_BYTES:
                failures.append("XImage cache bytes should stay under the limit")
            if "xsideui-mem:2" not in image_module._image_cache:
                failures.append("XImage cache should keep the newest entry")
            before_bytes = image_module._image_cache_bytes
            image_module._cache_image("xsideui-mem:2", sample)
            if image_module._image_cache_bytes != before_bytes:
                failures.append("XImage cache should not double count overwritten entry")
        finally:
            image_module._IMAGE_CACHE_MAX_BYTES = saved_limit
            image_module.clear_image_cache()

        click_image = x.XImage(QPixmap(8, 8))
        click_image.resize(60, 40)
        click_image.show()
        app.processEvents()
        clicks = []
        click_image.clicked.connect(lambda: clicks.append(1))

        def _send_mouse(kind, pos):
            point = QPointF(pos[0], pos[1])
            app.sendEvent(
                click_image,
                QMouseEvent(kind, point, point, Qt.LeftButton, Qt.LeftButton, Qt.NoModifier),
            )
            app.processEvents()

        _send_mouse(QEvent.MouseButtonPress, (5, 5))
        _send_mouse(QEvent.MouseButtonRelease, (5, 5))
        if len(clicks) != 1:
            failures.append("XImage should emit clicked on press and release")
        clicks.clear()
        _send_mouse(QEvent.MouseButtonPress, (5, 5))
        _send_mouse(QEvent.MouseButtonRelease, (40, 5))
        if clicks:
            failures.append("XImage should ignore click after dragging")
        cache_dir = tempfile.mkdtemp()
        cache_path = os.path.join(cache_dir, "xsideui-cache.png")
        first_pixmap = QPixmap(4, 4)
        first_pixmap.fill(QColor("#ff0000"))
        first_pixmap.save(cache_path, "PNG")
        cache_image_a = x.XImage(cache_path)
        cache_image_b = x.XImage(cache_path)
        if cache_image_b._original_pixmap is not cache_image_a._original_pixmap:
            failures.append("XImage should reuse cached pixmap for unchanged file")

        second_pixmap = QPixmap(8, 8)
        second_pixmap.fill(QColor("#00ff00"))
        second_pixmap.save(cache_path, "PNG")
        os.utime(cache_path, (time.time() + 5, time.time() + 5))
        cache_image_c = x.XImage(cache_path)
        if cache_image_c._original_pixmap is None or cache_image_c._original_pixmap.width() != 8:
            failures.append("XImage should invalidate cache when file changes")

        from xsideui.widgets.image import clear_image_cache
        clear_image_cache()
        try:
            os.remove(cache_path)
            os.rmdir(cache_dir)
        except OSError:
            pass

        click_image.hide()
        click_image.deleteLater()

        XI18N.set_language("zh_CN")
        if XI18N.x_tr("Save Image") != "保存图片":
            failures.append("XImage menu should be translatable")
        if XI18N.x_tr("Copy Image") != "复制图片":
            failures.append("XImage menu copy label should be translatable")
        if XI18N.x_tr("Refresh") != "刷新":
            failures.append("XImage menu refresh label should be translatable")
        XI18N.set_language("en_US")
        if XI18N.x_tr("Save Image") != "Save Image":
            failures.append("XImage menu should fall back to English")
        XI18N.set_language("zh_CN")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XImage: {type(exc).__name__}: {exc}")

    try:
        # zipimport 场景回归（BmScriptsBox 嵌入式形态）：包打进 zip 后
        # 内置译文必须按包内资源读取加载，Path(__file__) 定位在 zip 内恒失效
        import subprocess
        import zipfile

        src_pkg = ROOT / "src" / "xsideui"
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = os.path.join(tmp, "pure_packages.zip")
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for fp in sorted(src_pkg.rglob("*")):
                    if fp.is_file() and "__pycache__" not in fp.parts:
                        zf.write(fp, fp.relative_to(src_pkg.parent).as_posix())

            script_path = os.path.join(tmp, "zip_i18n_check.py")
            with open(script_path, "w", encoding="utf-8") as fh:
                fh.write(_ZIP_I18N_CHECK_CODE)

            proc = subprocess.run(
                [sys.executable, script_path, zip_path],
                capture_output=True, text=True, timeout=180, cwd=tmp,
            )
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout or "").strip().splitlines()
                tail = detail[-1] if detail else "no output"
                failures.append(f"XI18N zipimport regression failed: {tail}")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XI18N zipimport: {type(exc).__name__}: {exc}")

    try:
        combo = widgets.get("XComboBox")
        if combo is not None:
            combo.addItems(["a", "b", "c"])
            combo.resize(200, 34)
            combo.show()
            app.processEvents()
            popup = combo.view().window()
            # 模拟 windows11 style 在 polish 时偷装的 drop shadow，
            # showPopup 必须在弹层显示前清除，否则弹出首帧会露出黑色阴影角
            shadow_at_show = []
            if popup is not None:
                from xsideui.utils.qt_compat import QGraphicsDropShadowEffect, QObject

                popup.setGraphicsEffect(QGraphicsDropShadowEffect(popup))

                class _ShowShadowProbe(QObject):
                    def eventFilter(self, obj, ev):
                        if ev.type() == QEvent.Show:
                            shadow_at_show.append(obj.graphicsEffect() is not None)
                        return False

                probe = _ShowShadowProbe()
                popup.installEventFilter(probe)
            combo.showPopup()
            app.processEvents()
            popup = combo.view().window()
            if popup is not None and popup.graphicsEffect() is not None:
                failures.append("XComboBox popup should not use a drop shadow effect")
            if shadow_at_show and any(shadow_at_show):
                failures.append("XComboBox popup shadow must be cleared before show")
            combo.hidePopup()
            combo.hide()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XComboBox: {type(exc).__name__}: {exc}")

    try:
        line_edit = widgets.get("XLineEdit")
        if line_edit is not None:
            line_edit.setText("abc")
            app.processEvents()
            if not line_edit._clear_action.isVisible():
                failures.append("XLineEdit 有文本时清空按钮应显示")
            line_edit.clear()
            app.processEvents()
            if line_edit._clear_action.isVisible():
                failures.append("XLineEdit 无文本时清空按钮应隐藏")
            line_edit.setText("abc")
            line_edit.set_status(XInputStatus.ERROR)
            line_edit.set_status(None)
            line_edit.set_border_visible(False)
            if line_edit.border_visible() or line_edit._border_color() is not None:
                failures.append("XLineEdit hidden border should clear border color")
            line_edit.set_border_visible(True)
            if not line_edit.border_visible() or line_edit._border_color() is None:
                failures.append("XLineEdit shown border should restore border color")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XLineEdit: {type(exc).__name__}: {exc}")

    try:
        host = QWidget()
        flow = XFlowLayout(host)
        if not isinstance(flow.spacing(), int) or flow.spacing() < 0:
            failures.append("XFlowLayout.spacing() 返回值异常")
        host.resize(200, 100)
        host.show()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XFlowLayout: {type(exc).__name__}: {exc}")

    try:
        nav = widgets.get("XNavSimple")
        if nav is not None:
            nav.add_item("smoke-nav", icon_name=IconName.HOME, text="Home")
            nav.show()
            app.processEvents()
            nav_item = nav.get_item("smoke-nav")
            if type(nav).DEFAULT_RAIL_WIDTH != 48 or nav.rail_width() != nav.width():
                failures.append("XNavSimple rail width constant mismatch")
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                nav.hide()
                app.processEvents()
                nav.show()
                app.processEvents()
            if any("screenChanged" in str(item.message) for item in caught):
                failures.append("XNavSimple repeated show should not warn")

            if nav.width() != 48 or nav_item.width() != 40:
                failures.append(
                    f"XNavSimple 默认宽度异常: rail={nav.width()}, item={nav_item.width()}"
                )
            if abs(nav_item.tile_size() - 40) > 0.5:
                failures.append(f"XNavSimple 默认 tile 异常: {nav_item.tile_size()}")

            nav.setFixedWidth(36)
            app.processEvents()
            if nav_item.width() != 28 or abs(nav_item.tile_size() - 28) > 0.5:
                failures.append(
                    f"XNavSimple 收窄异常: item={nav_item.width()}, tile={nav_item.tile_size()}"
                )

            nav.setFixedWidth(60)
            app.processEvents()
            if nav_item.width() != 52 or abs(nav_item.tile_size() - 40) > 0.5:
                failures.append(
                    f"XNavSimple 加宽异常: item={nav_item.width()}, tile={nav_item.tile_size()}"
                )

            nav.set_icon_size(32)
            app.processEvents()
            if nav.width() != 60 or nav_item.width() != 52 or nav_item.height() != 50:
                failures.append(
                    f"XNavSimple.set_icon_size 布局异常: rail={nav.width()}, "
                    f"item={nav_item.width()}x{nav_item.height()}"
                )
            if abs(nav_item.tile_size() - 40) > 0.5:
                failures.append(f"XNavSimple tile 应保持方形上限 40: {nav_item.tile_size()}")

            # 窄导轨 + 大图标：只在放不下时加宽，tile 仍为方形
            nav.setFixedWidth(36)
            nav.set_icon_size(28)
            app.processEvents()
            if nav.width() != 40 or nav_item.width() != 32:
                failures.append(
                    f"XNavSimple 窄导轨扩容异常: rail={nav.width()}, item={nav_item.width()}"
                )
            if abs(nav_item.tile_size() - 32) > 0.5:
                failures.append(f"XNavSimple 窄导轨 tile 异常: {nav_item.tile_size()}")

            # tooltip 内容 / 可见性
            nav._pending_tooltip_item = nav_item
            nav._show_tooltip()
            app.processEvents()
            if not nav._tooltip.isVisible():
                failures.append("XNavSimple tooltip 未显示")
            if nav._tooltip._label.text() != nav_item.tooltip_text():
                failures.append("XNavSimple tooltip 文本不一致")
            nav._tooltip.hide_now()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XNavSimple: {type(exc).__name__}: {exc}")

    try:
        card = widgets.get("XCard")
        if card is not None:
            if card._card_border_color(False) != theme_manager.color("border.default"):
                failures.append("XCard 非 hover 边框颜色异常")
            card.set_clickable(True)
            if card._card_border_color(True) != theme_manager.color("text.tertiary"):
                failures.append("XCard clickable hover 边框颜色异常")
            if card._card_border_color(False) != theme_manager.color("border.default"):
                failures.append("XCard clickable 非 hover 边框颜色异常")
            card.set_clickable(False)
        for name in ("XHeaderCard", "XGroupCard"):
            widget = widgets.get(name)
            if widget is not None and widget._card_border_color(True) != theme_manager.color("border.default"):
                failures.append(f"{name} hover 时不应改变边框颜色")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XCard border: {type(exc).__name__}: {exc}")

    size_hosts = []
    try:
        for size in (XSize.LARGE, XSize.DEFAULT, XSize.SMALL, XSize.MINI):
            host = QWidget()
            host.resize(420, 80)
            row = QHBoxLayout(host)
            row.setContentsMargins(10, 10, 10, 10)
            row.setSpacing(20)

            cb = XCheckBox("check", size=size)
            rb = XRadioButton("radio", size=size)
            sw = XSwitch("On", "Off", size=size)
            row.addWidget(cb)
            row.addWidget(rb)
            row.addWidget(sw)

            host.show()
            app.processEvents()

            heights = {cb.height(), rb.height(), sw.height()}
            fonts = {cb.font().pixelSize(), rb.font().pixelSize(), sw.label.font().pixelSize()}
            if len(heights) != 1:
                failures.append(f"{size.value} CheckBox/Radio/Switch 行高不一致: {sorted(heights)}")
            if len(fonts) != 1:
                failures.append(f"{size.value} CheckBox/Radio/Switch 字体不一致: {sorted(fonts)}")

            key = size.value
            box = theme_manager.checkbox[key]["box_size"]
            diameter = theme_manager.radio[key]["radius"] * 2
            track = theme_manager.switch[key]["height"]
            if not (box == diameter == track):
                failures.append(
                    f"{size.value} 控件高度未统一: checkbox={box}, radio={diameter}, switch={track}"
                )

            cb_border = theme_manager.checkbox[key].get("border_width")
            rb_border = theme_manager.radio[key].get("border_width")
            if cb_border != rb_border:
                failures.append(
                    f"{size.value} CheckBox/Radio 边框宽度不一致: {cb_border} vs {rb_border}"
                )

            host.grab()
            size_hosts.append(host)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"CheckBox/Radio/Switch: {type(exc).__name__}: {exc}")

    try:
        from xsideui.utils.qt_compat import QColor

        theme_manager.set_theme("dark", animate=False)
        for label, cls in (("checkbox", XCheckBox), ("radio", XRadioButton)):
            widget = cls("smoke")
            widget._is_hover = False
            colors = widget._get_colors()
            for key in ("text", "border"):
                value = colors.get(key)
                if not isinstance(value, QColor) or not value.isValid():
                    failures.append(f"{label} {key} color is invalid in dark mode")
                elif value.name() == "#000000":
                    failures.append(f"{label} {key} should not turn black in dark mode")
            expected_border = theme_manager.semantic_qcolor("text.primary")
            if (colors.get("border").name(QColor.HexArgb)
                    != expected_border.name(QColor.HexArgb)):
                failures.append(f"{label} unchecked border should use default text color")
            widget.setChecked(True)
            selected = widget._get_colors()
            accent = theme_manager.color_qcolor("primary")
            if (QColor(selected.get("border")).name(QColor.HexArgb)
                    != accent.name(QColor.HexArgb)):
                failures.append(f"{label} selected border should use accent color")
            widget.close()
        theme_manager.set_theme("light", animate=False)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"checkbox/radio dark colors: {type(exc).__name__}: {exc}")

    if XLabel._scale_font_size(14) != 14:
        failures.append("XLabel._scale_font_size() should not multiply DPR")

    try:
        default_label = XLabel("smoke")
        custom_label = XLabel("smoke", size=14)
        heading_label = XLabel("smoke", style=XLabel.Style.H1)
        default_label.ensurePolished()
        custom_label.ensurePolished()
        heading_label.ensurePolished()
        if default_label.font().pixelSize() != custom_label.font().pixelSize():
            failures.append("XLabel default and custom font sizes should match")
        if abs(float(default_label.font().letterSpacing())) > 0.001:
            failures.append("XLabel default letter spacing should be 0")
        if abs(float(heading_label.font().letterSpacing())) > 0.001:
            failures.append("XLabel preset letter spacing should be 0")
        if "font-size" in heading_label.styleSheet() or "font-family" in heading_label.styleSheet():
            failures.append("XLabel font should be applied through QFont, not QSS")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XLabel font: {type(exc).__name__}: {exc}")

    try:
        icon = XIcon.get(IconName.HOME, size=24).icon()
        theme_manager.set_theme("light", animate=False)
        light_color = icon_sample_color(icon, size=48)
        theme_manager.set_theme("dark", animate=False)
        dark_color = icon_sample_color(icon, size=48)
        if light_color == dark_color:
            failures.append("XIcon QIcon should stay live after theme change")
        theme_manager.set_theme("light", animate=False)
        pixmap = XIcon.get(IconName.HOME, size=24).pixmap(dpr=2.5)
        if pixmap is None or pixmap.width() != 60 or abs(pixmap.devicePixelRatio() - 2.5) > 0.01:
            failures.append("XIcon 2.5 DPR pixmap size mismatch")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XIcon DPR: {type(exc).__name__}: {exc}")

    try:
        from xsideui.icon.xicon_engine import XIconEngine

        XIconEngine.clear_cache()
        color = "#165dff"
        for dpr, expected in ((1.0, 24), (1.25, 30), (4.0, 96)):
            value = XIconEngine.create_pixmap("home", 24, color, dpr=dpr)
            if (value is None or value.width() != expected
                    or abs(value.devicePixelRatio() - dpr) > 0.01):
                failures.append(f"XIcon 缓存 DPR={dpr} 尺寸错误")
        value = XIconEngine.create_pixmap("home", 24, color, dpr=1.0)
        if value is None or value.width() != 24 or abs(value.devicePixelRatio() - 1.0) > 0.01:
            failures.append("XIcon 缓存污染后 DPR=1.0 未返回 24px")
        multisize = XIconEngine.create_multisize_icon("home", 24, color)
        if QSize(24, 24) not in multisize.availableSizes():
            failures.append("XIcon QIcon 缺少 1.0 DPR 的 24px pixmap")
        if QSize(30, 30) not in multisize.availableSizes():
            failures.append("XIcon QIcon 缺少 1.25 DPR 的 30px pixmap")
        if XColor.TEXT_PRIMARY.value != "text.primary":
            failures.append("XColor.TEXT_PRIMARY 值不正确")
        if XIcon.get(IconName.HOME, size=16).color() != theme_manager.semantic_color("icon.default"):
            failures.append("XIcon.get 默认颜色不是 TEXT_PRIMARY")
        reset_icon = XIcon(IconName.HOME, color=XColor.PRIMARY)
        reset_icon.reset()
        if reset_icon.color() != theme_manager.semantic_color("icon.default"):
            failures.append("XIcon.reset 默认颜色不是 TEXT_1")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XIcon cache: {type(exc).__name__}: {exc}")

    try:
        from xsideui.widgets.xarrowbutton import XArrowButton
        from xsideui.widgets.lineedit import XLineEdit

        expected_icon = theme_manager.semantic_color("icon.secondary")
        if not theme_manager.semantic_color("icon.secondary"):
            failures.append("icon.secondary is not defined")
        arrow = XArrowButton(IconName.DOWN)
        if arrow._get_color() != expected_icon:
            failures.append("XArrowButton normal color should be icon.secondary")
        arrow._hovered = True
        if arrow._get_color() != expected_icon:
            failures.append("XArrowButton hover should keep icon.secondary")
        arrow.setEnabled(False)
        if arrow._get_color() != theme_manager.semantic_color("icon.disabled"):
            failures.append("XArrowButton disabled color should be icon.disabled")
        edit = widgets.get("XLineEdit") or XLineEdit(clearable=True)
        if edit._secondary_icon_color() != expected_icon:
            failures.append("XLineEdit action icons should use icon.secondary")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"input icon colors: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XCircleProgress, XProgressBar, XSlider
        from xsideui.widgets.switch import OnlySwitch
        from xsideui.utils.qt_compat import QColor

        theme_manager.set_theme("dark", animate=False)
        switch = OnlySwitch(color=XColor.SECONDARY)
        switch._is_hover = False
        thumb = switch._get_colors().get("thumb")
        if not isinstance(thumb, QColor) or not thumb.isValid() or thumb.name() == "#000000":
            failures.append("XSwitch dark thumb color is invalid")
        slider = XSlider(color=XColor.SECONDARY)
        if not slider._color.isValid() or slider._color.name() == "#000000":
            failures.append("XSlider secondary color is invalid in dark mode")
        for progress_cls in (XProgressBar, XCircleProgress):
            progress = progress_cls(color=XColor.SECONDARY)
            color = QColor(progress._color)
            if not color.isValid() or color.name() == "#000000":
                failures.append(f"{progress_cls.__name__} secondary color is invalid in dark mode")
        switch.close()
        slider.close()
        theme_manager.set_theme("light", animate=False)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"switch/slider/progress colors: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XNotif

        theme_manager.set_theme("dark", animate=False)
        notif = XNotif("notif", duration=0, animated=False, show_close=True)
        expected = theme_manager.semantic_color("icon.secondary")
        if notif.close_button._icon_color() != expected:
            failures.append("XNotif close icon should use icon.secondary")
        if not notif.close_button._icon_color().startswith("#"):
            failures.append("XNotif close icon color should be opaque")
        notif.close()
        theme_manager.set_theme("light", animate=False)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XNotif close icon: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XTextBadge, XIconBadge
        from xsideui.utils.qt_compat import QColor

        theme_manager.set_theme("dark", animate=False)
        target = QWidget()
        text_badge = XTextBadge(target, "5", color=XColor.SECONDARY)
        secondary = text_badge._get_color(XColor.SECONDARY)
        if not isinstance(secondary, QColor) or not secondary.isValid():
            failures.append("XTextBadge secondary color is invalid in dark mode")
        elif secondary.name() == "#000000":
            failures.append("XTextBadge secondary color should not be black")
        if secondary.name(QColor.HexArgb) != theme_manager.semantic_qcolor("icon.secondary").name(QColor.HexArgb):
            failures.append("XTextBadge secondary color should use icon.secondary")
        primary = text_badge._get_color(XColor.PRIMARY)
        if not primary.isValid() or primary.name() != theme_manager.color("primary"):
            failures.append("XTextBadge primary color should use primary seed")
        icon_badge = XIconBadge(target, IconName.HOME, color=XColor.SECONDARY)
        if icon_badge._color != XColor.SECONDARY:
            failures.append("XIconBadge color assignment failed")
        text_badge.detach()
        icon_badge.detach()
        target.deleteLater()
        theme_manager.set_theme("light", animate=False)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"badge colors: {type(exc).__name__}: {exc}")

    try:
        from xsideui.widgets.title_bar import _TitleBarButton

        button = _TitleBarButton(IconName.MINUS)
        button._native_hover = False
        for theme_name in ("light", "dark"):
            theme_manager.set_theme(theme_name, animate=False)
            expected = theme_manager.semantic_color("icon.secondary")
            if button._icon_color() != expected:
                failures.append(f"titlebar normal icon color mismatch in {theme_name}")
            if not expected.startswith("#"):
                failures.append(f"titlebar icon color should be opaque hex in {theme_name}")
            button.setEnabled(False)
            if button._icon_color() != theme_manager.semantic_color("icon.disabled"):
                failures.append(f"titlebar disabled icon color mismatch in {theme_name}")
            button.setEnabled(True)
        button._is_close = True
        button._native_hover = True
        if button._icon_color() != theme_manager.semantic_color("text.inverse"):
            failures.append("titlebar close hover icon should be text.inverse")
        theme_manager.set_theme("light", animate=False)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"titlebar icon colors: {type(exc).__name__}: {exc}")

    try:
        image = XImage(alt="image failed")
        image_errors = []
        image.error.connect(lambda: image_errors.append(1))
        image.set_source(b"not-an-image")
        app.processEvents()
        if not image_errors:
            failures.append("XImage invalid bytes should emit error once")
        if not image._error:
            failures.append("XImage invalid bytes should enter error state")
        image.close()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XImage error: {type(exc).__name__}: {exc}")

    try:
        tab = widgets.get("XTabWidget")
        if tab is not None:
            for label in ("tab-a", "tab-b"):
                tab.addTab(QWidget(), label)
            tab.setTabText(0, "tab-c")
            tab.setCurrentIndex(1)
            app.processEvents()
            if tab.count() != 2:
                failures.append("XTabWidget 添加标签页数量异常")
            tab.removeTab(0)
            app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XTabWidget: {type(exc).__name__}: {exc}")

    try:
        for size in (XSize.MINI, XSize.SMALL, XSize.DEFAULT, XSize.LARGE):
            combo_host = QWidget()
            combo_host.setStyleSheet("background: white;")
            combo = XComboBox(size=size, parent=combo_host)
            combo.addItems(["a", "b"])
            combo.resize(160, combo.sizeHint().height())
            combo_host.show()
            combo.show()
            app.processEvents()
            combo.grab()

            btn = combo._arrow_btn
            rect = btn.rect().adjusted(2, 2, -2, -2)
            target = max(1, min(rect.width(), rect.height()))
            if btn._last_icon_size != target:
                failures.append(
                    f"XComboBox({size.value}) 箭头图标尺寸 "
                    f"{btn._last_icon_size} != 绘制矩形 {target}"
                )

            icon = XIcon.get(
                name=IconName.DOWN,
                color=theme_manager.color("text.primary"),
                size=target,
            ).icon()
            try:
                pixmap = icon.pixmap(QSize(target, target), 1.0)
            except TypeError:
                pixmap = icon.pixmap(QSize(target, target))
            logical_width = pixmap.width() / max(1.0, pixmap.devicePixelRatio())
            if abs(logical_width - target) > 0.51:
                failures.append(
                    f"XComboBox({size.value}) {target}px 图标请求返回逻辑宽度 {logical_width}px"
                )

            arrow_image = btn.grab().toImage()
            dark_x = []
            dark_y = []
            for y in range(arrow_image.height()):
                for x in range(arrow_image.width()):
                    color = arrow_image.pixelColor(x, y)
                    if color.red() < 230 and color.green() < 230:
                        dark_x.append(x)
                        dark_y.append(y)
            if not dark_x or max(dark_x) >= arrow_image.width() - 1 or max(dark_y) >= arrow_image.height() - 1:
                failures.append(f"XComboBox({size.value}) 箭头右侧或底部被裁切")
            combo_host.close()
            app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XComboBox arrow: {type(exc).__name__}: {exc}")

    # 触发自绘组件的 paintEvent，覆盖 painter 枚举等渲染路径
    for name in (
        "XSlider", "XProgressBar", "XCircleProgress", "XSwitch", "XCheckBox",
        "XRadioButton", "XLineEdit", "XListWidget", "XListView", "XTableWidget",
        "XTabWidget", "XComboBox", "XSpinBox", "XDateEdit", "XTimeEdit",
        "XDateTimeEdit", "XCard", "XHeaderCard", "XGroupCard", "XGroupBox",
        "XCollapse", "XUpload", "XPagination",
    ):
        widget = widgets.get(name)
        if widget is None:
            continue
        try:
            widget.resize(220, 80)
            widget.show()
            app.processEvents()
            widget.grab()
        except Exception as exc:  # noqa: BLE001
            failures.append(f"render {name}: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XWidget

        win = XWidget(title="smoke-window", show_max=False, show_dark=False)
        if hasattr(win.title_bar, "max_button"):
            failures.append("XWidget(show_max=False) should not create max_button")

        win.set_title("")
        win.set_logo(IconName.XSIDEUI)
        win.addWidget(XLabel("content-a"))
        win.addWidget(XLabel("content-b"))
        win.addLayout(QVBoxLayout())
        win.show()
        app.processEvents()
        app.processEvents()

        if not win._content_mounted or win.base_container_layout.count() != 3:
            failures.append(
                "XWidget should mount all pre-show contents: "
                f"mounted={win._content_mounted}, "
                f"count={win.base_container_layout.count()}"
            )
        if win.title_bar.title_label.objectName() != "xtitlebartitle":
            failures.append("XTitleBar title label objectName mismatch")
        if win.title_bar.title_label.textInteractionFlags() != Qt.NoTextInteraction:
            failures.append("XTitleBar title label should not be selectable")
        if win._is_titlebar_interactive(win.title_bar.title_label):
            failures.append("XTitleBar title label should be draggable")
        if not win._is_titlebar_interactive(win.title_bar.close_button):
            failures.append("XTitleBar close button should be interactive")
        if win.title_bar.icon_label.pixmap() is None:
            failures.append("XTitleBar icon label has no pixmap")
        logo_icon = XIcon.get(IconName.XSIDEUI).icon()
        logo_dpr = win.title_bar.devicePixelRatioF()
        expected_logo_px = max(1, int(18 * logo_dpr + 0.5))
        logo_pix = win.title_bar._logo_pixmap(logo_icon)
        if logo_pix is not None and logo_pix.width() / logo_pix.devicePixelRatio() > 18.5:
            failures.append("XTitleBar logo logical size exceeds 18px")
        if logo_pix is not None and logo_pix.width() != expected_logo_px:
            failures.append(
                f"XTitleBar logo pixmap width should be {expected_logo_px}px, got {logo_pix.width()}"
            )
        win.title_bar.set_logo(logo_icon)
        label_pix = win.title_bar.icon_label.pixmap()
        if label_pix is None or label_pix.width() != expected_logo_px:
            failures.append("XTitleBar logo label should keep the expected physical size")
        win.showMaximized()
        app.processEvents()
        win.showNormal()
        app.processEvents()
        win.close()
        app.processEvents()

        anim_win = XWidget(title="smoke-anim", show_animation=False)
        if anim_win.show_animation:
            failures.append("XWidget(show_animation=False) ignored")
        anim_win.show()
        app.processEvents()
        anim_win.stop_show_animation()
        if anim_win.is_show_animating():
            failures.append("XWidget.stop_show_animation should stop the animation")
        anim_win.close()
        app.processEvents()

        corner_win = XWidget(
            title="smoke-corner",
            show_animation=True,
            show_duration=80,
            show_offset=8,
            show_dark=False,
        )
        corner_win.show()
        wait_for_show_animation(app, corner_win)
        first_corner = get_dwm_corner_preference(corner_win)
        corner_win.hide()
        app.processEvents()
        corner_win.show()
        wait_for_show_animation(app, corner_win)
        second_corner = get_dwm_corner_preference(corner_win)
        if abs(corner_win.windowOpacity() - 1.0) > 0.01:
            failures.append("XWidget corner test opacity should be 1.0")
        if first_corner is not None and second_corner is not None:
            if first_corner != 2:
                failures.append(
                    f"XWidget first show corner preference should be 2, got {first_corner}"
                )
            if second_corner != 2:
                failures.append(
                    "XWidget corner preference should stay 2 after hide/show, "
                    f"got {second_corner}"
                )
        corner_win.close()
        app.processEvents()

        minimize_win = XWidget(title="smoke-minimize", show_animation=True)
        minimize_win.show()
        app.processEvents()
        minimize_win.showMinimized()
        app.processEvents()
        if minimize_win.windowOpacity() <= 0.0:
            failures.append("XWidget minimized opacity should not become 0")
        minimize_win.showNormal()
        app.processEvents()
        if not minimize_win.isVisible():
            failures.append("XWidget should be visible after taskbar-style restore")
        if abs(minimize_win.windowOpacity() - 1.0) > 0.01:
            failures.append("XWidget restored window opacity should be 1.0")
        minimize_win.close()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XWidget: {type(exc).__name__}: {exc}")

    try:
        dlg = XDialog(title="smoke-dialog", logo=None)
        if dlg.windowTitle() != "smoke-dialog":
            failures.append("XDialog initial window title mismatch")
        if not dlg.windowIcon().isNull():
            failures.append("XDialog logo=None should not set a window icon")
        if hasattr(dlg.title_bar, "icon_label"):
            failures.append("XDialog logo=None should not create an icon label")
        if dlg.root_layout.contentsMargins().left() < 16:
            failures.append("XDialog shadow margin is too small")

        dlg.set_logo(IconName.XSIDEUI)
        if dlg.windowIcon().isNull():
            failures.append("XDialog.set_logo(IconName) should set a window icon")
        if not hasattr(dlg.title_bar, "icon_label"):
            failures.append("XDialog.set_logo(IconName) should create an icon label")

        dlg.set_logo(None)
        if not dlg.windowIcon().isNull():
            failures.append("XDialog.set_logo(None) should clear the window icon")
        if not dlg.title_bar.icon_label.isHidden():
            failures.append("XDialog.set_logo(None) should hide the icon label")

        dlg.resize(460, 300)
        dlg.resize_content(360, 260)
        if (dlg.content_size().width(), dlg.content_size().height()) != (360, 260):
            failures.append("XDialog.resize_content size mismatch")
        if dlg.content_rect().left() != XDialog.SHADOW_MARGIN:
            failures.append("XDialog.content_rect margin mismatch")
        close_rect = dlg.title_bar.close_button.geometry()
        close_rect.moveTopLeft(
            dlg.title_bar.close_button.mapTo(dlg, QPoint(0, 0))
        )
        grip_rect = dlg.grips[3].geometry()
        if close_rect.intersects(grip_rect):
            failures.append("XDialog top-right size grip overlaps close button")

        dlg.show()
        app.processEvents()
        if dlg.parent() is None:
            avail_center = dlg.screen().availableGeometry().center()
            frame_center = dlg.frameGeometry().center()
            if abs(frame_center.x() - avail_center.x()) > 1 or abs(
                frame_center.y() - avail_center.y()
            ) > 1:
                failures.append("XDialog without parent should be screen-centered")
        press_ev = QMouseEvent(
            QEvent.MouseButtonPress, QPointF(5, 5), QPointF(5, 5),
            Qt.LeftButton, Qt.LeftButton, Qt.NoModifier,
        )
        drag_ev = QMouseEvent(
            QEvent.MouseMove, QPointF(25, 25), QPointF(25, 25),
            Qt.NoButton, Qt.LeftButton, Qt.NoModifier,
        )
        release_ev = QMouseEvent(
            QEvent.MouseButtonRelease, QPointF(25, 25), QPointF(25, 25),
            Qt.LeftButton, Qt.NoButton, Qt.NoModifier,
        )
        if not dlg.eventFilter(dlg.title_bar, press_ev) or not dlg._is_dragging:
            failures.append("XDialog title bar press should start dragging")
        if not dlg.eventFilter(dlg.title_bar, drag_ev) or not dlg._is_dragging:
            failures.append("XDialog title bar move should keep dragging")
        if not dlg.eventFilter(dlg.title_bar, release_ev) or dlg._is_dragging:
            failures.append("XDialog title bar release should stop dragging")
        dlg.resize(480, 320)
        dlg.close()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XDialog: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XMenu

        theme_manager.set_theme("light", animate=False)
        menu = XMenu()
        action = menu.add_action(
            "themed-icon",
            icon=XIcon.get(IconName.FILE_ADD, size=16),
        )
        submenu = menu.add_submenu(
            "themed-submenu",
            icon=XIcon.get(IconName.MORE, size=16),
        )
        light_color = icon_sample_color(action.icon())
        submenu_light_color = icon_sample_color(submenu.menuAction().icon())
        theme_manager.set_theme("dark", animate=False)
        app.processEvents()
        dark_color = icon_sample_color(action.icon())
        submenu_dark_color = icon_sample_color(submenu.menuAction().icon())
        if light_color == dark_color:
            failures.append("XMenu XIcon action should refresh after theme change")
        if submenu_light_color == submenu_dark_color:
            failures.append("XMenu XIcon submenu should refresh after theme change")
        theme_manager.set_theme("light", animate=False)
        menu.close()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XMenu themed icons: {type(exc).__name__}: {exc}")

    try:
        # Qt 6.7+ windows11 style 会给菜单 popup 偷装 QGraphicsDropShadowEffect，
        # 在透明圆角窗口上渲染出右下角黑色残留（QTBUG-134257）；
        # XMenu.showEvent 必须移除任何 style/外部安装的 effect
        from xsideui import XMenu
        from xsideui.utils.qt_compat import QGraphicsDropShadowEffect

        menu = XMenu()
        menu.add_action("shadow-test")
        menu.setGraphicsEffect(QGraphicsDropShadowEffect(menu))
        menu.show()
        app.processEvents()
        if menu.graphicsEffect() is not None:
            failures.append("XMenu should drop style-installed shadow effect on show")
        menu.hide()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XMenu shadow cleanup: {type(exc).__name__}: {exc}")

    try:
        group_box = widgets.get("XGroupBox")
        if group_box is not None:
            group_box.resize(240, 120)
            group_box.show()
            app.processEvents()
            if group_box._border_top_inset() <= 0:
                failures.append("XGroupBox border top should align with the title center")
            group_box.setTitle("")
            if group_box._border_top_inset() != 0:
                failures.append("XGroupBox without title should keep a full top border")
            group_box.retranslateUi()
            group_box.hide()
            app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XGroupBox title alignment: {type(exc).__name__}: {exc}")

    try:
        from xsideui.utils.qt_compat import (
            QComboBox, QListWidget, QListWidgetItem, QTableWidget,
            QTableWidgetItem, QTabWidget,
        )

        theme_manager.set_theme("light", animate=False)
        icon = XIcon.get(IconName.MORE, size=48).icon()

        def check_live_icon_widget(name, widget):
            widget.resize(400, 160)
            widget.show()
            app.processEvents()
            widget.repaint()
            app.processEvents()
            light = image_has_color(
                widget.grab().toImage(),
                theme_manager.color("icon.default"),
            )
            theme_manager.set_theme("dark", animate=False)
            widget.repaint()
            app.processEvents()
            dark = image_has_color(
                widget.grab().toImage(),
                theme_manager.color("icon.default"),
            )
            if not light or not dark:
                failures.append(f"{name} should paint live XIcon colors")
            theme_manager.set_theme("light", animate=False)
            widget.close()
            app.processEvents()

        list_widget = QListWidget()
        list_widget.setIconSize(QSize(48, 48))
        list_widget.setGridSize(QSize(180, 70))
        list_widget.addItem(QListWidgetItem(icon, "item"))
        check_live_icon_widget("QListWidget", list_widget)

        table_widget = QTableWidget(1, 1)
        table_widget.setIconSize(QSize(48, 48))
        table_item = QTableWidgetItem("item")
        table_item.setIcon(icon)
        table_widget.setItem(0, 0, table_item)
        check_live_icon_widget("QTableWidget", table_widget)

        tab_widget = QTabWidget()
        tab_widget.setIconSize(QSize(48, 48))
        tab_widget.addTab(QWidget(), icon, "tab")
        check_live_icon_widget("QTabWidget", tab_widget)

        combo_widget = QComboBox()
        combo_widget.setIconSize(QSize(48, 48))
        combo_widget.addItem(icon, "item")
        check_live_icon_widget("QComboBox", combo_widget)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"live icon widgets: {type(exc).__name__}: {exc}")

    try:
        from xsideui import XCollapse, XListWidget, XListView, XNotif, XTableWidget, XWidget

        theme_manager.set_theme("light", animate=False)
        empty_widgets = (
            ("XListWidget", lambda: XListWidget()),
            ("XListView", lambda: XListView()),
            ("XTableWidget", lambda: XTableWidget(headers=["A"])),
        )
        for name, factory in empty_widgets:
            widget = factory()
            widget.show()
            app.processEvents()
            before = pixmap_sample_color(widget._empty_icon._source)
            theme_manager.set_theme("dark", animate=False)
            app.processEvents()
            after = pixmap_sample_color(widget._empty_icon._source)
            if before == after:
                failures.append(f"{name} empty icon should refresh after theme change")
            theme_manager.set_theme("light", animate=False)
            widget.close()
            app.processEvents()

        notif = XNotif.success("smoke", duration=0, animated=False)
        app.processEvents()
        notif_light = icon_sample_color(notif.icon_button.icon(), size=18)
        theme_manager.set_theme("dark", animate=False)
        app.processEvents()
        notif_dark = icon_sample_color(notif.icon_button.icon(), size=18)
        if notif_light == notif_dark:
            failures.append("XNotif icon should follow theme change")
        theme_manager.set_theme("light", animate=False)
        notif.close()
        app.processEvents()

        for expanded in (True, False):
            collapse = XCollapse("smoke", expanded=expanded)
            collapse.show()
            app.processEvents()
            expected_arrow = IconName.DOWN if expanded else IconName.RIGHT
            if collapse.arrow._x_icon_name != expected_arrow:
                failures.append("XCollapse arrow initial state mismatch")
            theme_manager.set_theme("dark", animate=False)
            app.processEvents()
            if collapse.arrow._x_icon_name != expected_arrow:
                failures.append("XCollapse arrow should survive theme change")
            theme_manager.set_theme("light", animate=False)
            collapse.close()
            app.processEvents()

        title_win = XWidget(title="smoke-theme-icon", show_animation=False)
        title_win.show()
        app.processEvents()
        if title_win.title_bar.theme_btn._icon_name != IconName.SUN:
            failures.append("XTitleBar theme button should be SUN in light theme")
        theme_manager.set_theme("dark", animate=False)
        app.processEvents()
        if title_win.title_bar.theme_btn._icon_name != IconName.MOON:
            failures.append("XTitleBar theme button should be MOON in dark theme")
        theme_manager.set_theme("light", animate=False)
        title_win.close()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"theme icon regressions: {type(exc).__name__}: {exc}")

    audit_qss_selectors(stylesheets.get("light", ""), failures)

    try:
        for name, widget in widgets.items():
            overlay = getattr(widget, "_border_overlay", None)
            if overlay is None:
                continue
            overlay.sync()
            if not overlay.testAttribute(Qt.WA_TransparentForMouseEvents):
                failures.append(f"{name} 边框层未设置鼠标穿透")
            parent = overlay.parentWidget()
            if parent is not None and overlay.geometry() != parent.rect():
                failures.append(f"{name} 边框层几何未与父控件同步")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"border overlay: {type(exc).__name__}: {exc}")

    if theme_manager.registry.has_theme(original_theme):
        theme_manager.set_theme(original_theme, animate=False)

    if failures:
        print(f"FAIL ({QT_MODULE}, Qt {QT_VERSION})")
        for item in failures:
            print(f" - {item}")
        return 1

    print(f"PASS ({QT_MODULE}, Qt {QT_VERSION}) - {len(widgets)} widgets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
