"""XSideUI 跨绑定冒烟测试（PySide2 / PySide6）

用法:
    set QT_QPA_PLATFORM=offscreen && python tools/compat_smoke.py
    QT_QPA_PLATFORM=offscreen python tools/compat_smoke.py

退出码 0 表示通过，1 表示存在失败项。
"""

import os
import re
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from xsideui.utils.qt_compat import (  # noqa: E402
    QApplication,
    QHBoxLayout,
    QPoint,
    QSize,
    QVBoxLayout,
    QWidget,
    Qt,
    QT_MODULE,
    QT_VERSION,
    get_font_families,
)

PLACEHOLDER = re.compile(r"\{[A-Za-z0-9_]+\}")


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
        "XListWidget": lambda: x.XListWidget(empty_text="smoke-empty"),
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
        "XTableWidget": x.XTableWidget,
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
        XComboBox,
        XDialog,
        XFlowLayout,
        XIcon,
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

    # P0-2: Signal(str).emit() 必须带参数
    try:
        theme_manager.set_primary_colors(
            {theme_manager.theme_name: theme_manager.colors.primary}
        )
    except Exception as exc:  # noqa: BLE001
        failures.append(f"set_primary_colors: {type(exc).__name__}: {exc}")

    # 内置翻译
    try:
        XI18N.set_language("zh_CN")
        if XI18N.x_tr("Empty Data") == "Empty Data":
            failures.append("i18n: Empty Data 未从 langs/zh_CN.qm 翻译")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"i18n: {type(exc).__name__}: {exc}")

    widgets, build_failures = build_widgets()
    failures.extend(build_failures)

    # 组件行为回归
    try:
        list_widget = widgets.get("XListWidget")
        if list_widget is not None:
            if list_widget.empty_text() != "smoke-empty":
                failures.append("XListWidget.empty_text() 返回值不正确")
            list_widget.set_empty_text("changed").set_show_border(True)
            if list_widget._empty_widget.isHidden():
                failures.append("XListWidget 空状态应为可见")
            list_widget.addItems(["a"])
            app.processEvents()
            if not list_widget._empty_widget.isHidden():
                failures.append("XListWidget 添加数据后空状态应隐藏")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XListWidget: {type(exc).__name__}: {exc}")

    try:
        list_view = widgets.get("XListView")
        if list_view is not None:
            list_view.set_show_border(False)
            list_view.set_alternating_row_colors(True)
            list_view.set_item_spacing(4)
            list_view.set_grid_size(10)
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
            table._set_hover_row(0, force=True)
            app.processEvents()
            if not table._hover_overlay.isVisible() or table._hover_overlay.width() <= 0:
                failures.append("XTableWidget row hover overlay should be visible")
            table.selectRow(0)
            app.processEvents()
            if table._hover_overlay.isVisible():
                failures.append("XTableWidget hover should hide for selected row")
            table.hide()

            table.setRowCount(0)
            app.processEvents()
            if table._empty_widget.isHidden():
                failures.append("XTableWidget empty state should restore")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XTableWidget: {type(exc).__name__}: {exc}")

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
            if card._card_border_color(False) != theme_manager.colors.border:
                failures.append("XCard 非 hover 边框颜色异常")
            card.set_clickable(True)
            if card._card_border_color(True) != theme_manager.colors.text_3:
                failures.append("XCard clickable hover 边框颜色异常")
            if card._card_border_color(False) != theme_manager.colors.border:
                failures.append("XCard clickable 非 hover 边框颜色异常")
            card.set_clickable(False)
        for name in ("XHeaderCard", "XGroupCard"):
            widget = widgets.get(name)
            if widget is not None and widget._card_border_color(True) != theme_manager.colors.border:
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

    if XLabel._scale_font_size(14) != 14:
        failures.append("XLabel._scale_font_size() should not multiply DPR")

    try:
        default_label = XLabel("smoke")
        custom_label = XLabel("smoke", size=14)
        default_label.ensurePolished()
        custom_label.ensurePolished()
        if default_label.font().pixelSize() != custom_label.font().pixelSize():
            failures.append("XLabel default and custom font sizes should match")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XLabel font: {type(exc).__name__}: {exc}")

    try:
        icon = XIcon.get(IconName.HOME, size=24).icon()
        if QSize(60, 60) not in icon.availableSizes():
            failures.append("XIcon should include the 2.5 DPR pixmap")
        pixmap = XIcon.get(IconName.HOME, size=24).pixmap(dpr=2.5)
        if pixmap is None or pixmap.width() != 60 or abs(pixmap.devicePixelRatio() - 2.5) > 0.01:
            failures.append("XIcon 2.5 DPR pixmap size mismatch")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XIcon DPR: {type(exc).__name__}: {exc}")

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
            combo = XComboBox(size=size)
            combo.addItems(["a", "b"])
            combo.resize(160, combo.sizeHint().height())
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
                color=theme_manager.colors.text_1,
                size=target,
            ).icon()
            pixmap = icon.pixmap(QSize(target, target))
            if pixmap.width() != target:
                failures.append(
                    f"XComboBox({size.value}) {target}px 图标请求返回 {pixmap.width()}px"
                )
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
        win.showMaximized()
        app.processEvents()
        win.showNormal()
        app.processEvents()
        win.close()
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
        dlg.resize(480, 320)
        dlg.close()
        app.processEvents()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"XDialog: {type(exc).__name__}: {exc}")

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

    if failures:
        print(f"FAIL ({QT_MODULE}, Qt {QT_VERSION})")
        for item in failures:
            print(f" - {item}")
        return 1

    print(f"PASS ({QT_MODULE}, Qt {QT_VERSION}) - {len(widgets)} widgets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
