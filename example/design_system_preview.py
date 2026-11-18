"""XSideUI Ant Design 5 Compact design-system preview.

Run:
    python example/design_system_preview.py
    QT_SCALE_FACTOR=1.25 python example/design_system_preview.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.xsideui import (
    IconName,
    XButtonVariant,
    XCheckBox,
    XColor,
    XComboBox,
    XHeaderCard,
    XIcon,
    XLabel,
    XLineEdit,
    XListView,
    XListBadge,
    XListItemRole,
    XPagination,
    XProgressBar,
    XPushButton,
    XRadioButton,
    XScrollArea,
    XSize,
    XSlider,
    XSwitch,
    XWidget,
    theme_manager,
)
from src.xsideui.utils.qt_compat import (
    QApplication,
    QFrame,
    QGridLayout,
    QItemSelectionModel,
    QHBoxLayout,
    QLabel,
    QSize,
    QStandardItem,
    QStandardItemModel,
    QTimer,
    QVBoxLayout,
    QWidget,
    Qt,
    exec_app,
)


PALETTE_FAMILIES = ("primary", "success", "warning", "error", "info", "neutral")
SEMANTIC_TOKENS = (
    "text.primary",
    "text.secondary",
    "text.tertiary",
    "bg.canvas",
    "bg.surface",
    "border.default",
    "border.subtle",
    "fill.hover",
    "fill.pressed",
    "fill.selected",
    "fill.track",
)
SPACING_TOKENS = ("xxs", "xs", "s", "m", "l", "xl", "xxl", "xxxl", "huge")
ICON_COLORS = (
    ("TEXT_PRIMARY", XColor.TEXT_PRIMARY),
    ("TEXT_SECONDARY", XColor.TEXT_SECONDARY),
    ("PRIMARY", XColor.PRIMARY),
    ("SUCCESS", XColor.SUCCESS),
    ("WARNING", XColor.WARNING),
    ("DANGER", XColor.DANGER),
)


def token_px(value, fallback=0):
    try:
        return int(str(value).replace("px", "").strip())
    except (TypeError, ValueError):
        return fallback


class DesignSystemPreview(XWidget):
    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self._swatches = []
        self._semantic_swatches = []
        self._layer_swatches = []
        self._dpr_label = None
        self._theme_label = None
        self._icon_labels = []
        self._init_ui()
        theme_manager.theme_changed.connect(self._refresh_tokens)
        QTimer.singleShot(0, self._refresh_tokens)

    def _init_ui(self):
        self.set_title("XSideUI · Ant Design 5 Compact")
        self.resize(1120, 820)

        self._theme_label = XLabel("", style=XLabel.Style.SECONDARY)
        self.add_title_bar_widget(self._theme_label)
        theme_button = XPushButton(
            "切换明暗",
            icon=IconName.SYSTEM,
            variant=XButtonVariant.TEXT,
            size=XSize.SMALL,
        )
        theme_button.clicked.connect(theme_manager.toggle_theme)
        self.add_title_bar_widget(theme_button)

        scroll = XScrollArea()
        scroll.setWidgetResizable(True)
        scroll.set_scrollbar_visible(True, False)
        self.addWidget(scroll)

        content = QWidget()
        self.content = content
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        header.addWidget(XLabel("Design Tokens", style=XLabel.Style.H2))
        header.addStretch()
        self._dpr_label = XLabel("", style=XLabel.Style.SECONDARY)
        header.addWidget(self._dpr_label)
        layout.addLayout(header)
        layout.addWidget(XLabel(
            "Ant Design 5 Compact · 100% / 125% DPR · Light / Dark semantic tokens",
            style=XLabel.Style.SECONDARY,
        ))

        self._build_palette(layout)
        self._build_semantic(layout)
        self._build_background_layers(layout)
        self._build_typography(layout)
        self._build_spacing(layout)
        self._build_controls(layout)
        self._build_states(layout)
        self._build_list(layout)
        self._build_icons(layout)
        layout.addStretch()

    def _build_palette(self, root):
        card = XHeaderCard("色板 Palette")
        body = QVBoxLayout()
        body.setSpacing(8)
        for family in PALETTE_FAMILIES:
            row = QHBoxLayout()
            row.setSpacing(6)
            row.addWidget(XLabel(family, style=XLabel.Style.SECONDARY, size=12))
            for step in range(1, 11):
                swatch = QFrame()
                swatch.setFixedSize(42, 28)
                swatch.setToolTip(f"{family}-{step}")
                row.addWidget(swatch)
                self._swatches.append((swatch, family, step))
            row.addStretch()
            body.addLayout(row)
        card.addLayout(body)
        root.addWidget(card)

    def _build_semantic(self, root):
        card = XHeaderCard("语义色 Semantic")
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        for index, name in enumerate(SEMANTIC_TOKENS):
            column = index % 5
            row = index // 5
            item = QVBoxLayout()
            item.setSpacing(4)
            swatch = QFrame()
            swatch.setFixedHeight(24)
            value = QLabel()
            value.setObjectName("design-semantic-value")
            item.addWidget(swatch)
            item.addWidget(value)
            item.addWidget(XLabel(name, style=XLabel.Style.SECONDARY, size=10))
            grid.addLayout(item, row, column)
            self._semantic_swatches.append((swatch, value, name))
        card.addLayout(grid)
        root.addWidget(card)

    def _build_background_layers(self, root):
        card = XHeaderCard("背景层级 Background Layers")
        body = QHBoxLayout()
        body.setSpacing(12)
        layers = (
            ("bg.canvas", "Canvas", "标题栏 / 导航栏"),
            ("bg.surface", "Surface", "内容 / 卡片 / 控件"),
            ("fill.track", "Track", "Slider / Switch"),
        )
        for token, name, role in layers:
            item = QVBoxLayout()
            item.setSpacing(4)
            swatch = QFrame()
            swatch.setMinimumSize(180, 64)
            value = QLabel()
            item.addWidget(swatch)
            item.addWidget(XLabel(name, style=XLabel.Style.H4))
            item.addWidget(XLabel(role, style=XLabel.Style.SECONDARY, size=10))
            item.addWidget(value)
            body.addLayout(item)
            self._layer_swatches.append((swatch, value, token))
        body.addStretch()
        card.addLayout(body)
        root.addWidget(card)

    def _build_typography(self, root):
        card = XHeaderCard("字体 Typography")
        body = QVBoxLayout()
        body.setSpacing(4)
        body.addWidget(XLabel("H1 · Page title", style=XLabel.Style.H1))
        body.addWidget(XLabel("H2 · Section title", style=XLabel.Style.H2))
        body.addWidget(XLabel("H3 · Block title", style=XLabel.Style.H3))
        body.addWidget(XLabel("H4 · Strong body", style=XLabel.Style.H4))
        body.addWidget(XLabel("Body · 14px Regular", style=XLabel.Style.BODY))
        body.addWidget(XLabel("Caption · 12px secondary", style=XLabel.Style.CAPTION))
        body.addWidget(XLabel("Disabled · non-interactive text", style=XLabel.Style.DISABLED))
        card.addLayout(body)
        root.addWidget(card)

    def _build_spacing(self, root):
        card = XHeaderCard("间距 Spacing")
        body = QVBoxLayout()
        for key in SPACING_TOKENS:
            value = token_px(theme_manager.spacing.get(key, 0))
            row = QHBoxLayout()
            row.addWidget(XLabel(f"{key} · {value}px", style=XLabel.Style.SECONDARY, size=12))
            bar = QFrame()
            bar.setFixedSize(max(2, value), 10)
            bar.setProperty("tokenBar", True)
            row.addWidget(bar)
            row.addStretch()
            body.addLayout(row)
        card.addLayout(body)
        root.addWidget(card)

    def _build_controls(self, root):
        card = XHeaderCard("控件 Controls")
        body = QVBoxLayout()
        body.setSpacing(10)

        sizes = QHBoxLayout()
        for size in (XSize.MINI, XSize.SMALL, XSize.DEFAULT, XSize.LARGE):
            sizes.addWidget(XPushButton(size.value.title(), size=size))
        sizes.addStretch()
        body.addLayout(sizes)

        inputs = QHBoxLayout()
        inputs.addWidget(XLineEdit(placeholder="Text input", clearable=True))
        combo = XComboBox()
        combo.addItems(["Compact", "Default", "Comfortable"])
        inputs.addWidget(combo)
        inputs.addWidget(XSwitch(text_on="Switch", text_off="Switch", checked=True))
        inputs.addWidget(XCheckBox("Checkbox"))
        inputs.addWidget(XRadioButton("Radio"))
        inputs.addStretch()
        body.addLayout(inputs)

        feedback = QHBoxLayout()
        slider = XSlider()
        slider.setValue(64)
        feedback.addWidget(slider, 2)
        progress = XProgressBar()
        progress.setValue(68)
        feedback.addWidget(progress, 2)
        feedback.addWidget(XPagination(total=50))
        feedback.addStretch()
        body.addLayout(feedback)

        card.addLayout(body)
        root.addWidget(card)

    def _build_states(self, root):
        card = XHeaderCard("状态 States")
        body = QVBoxLayout()
        body.setSpacing(10)
        variants = (
            XButtonVariant.SOLID,
            XButtonVariant.OUTLINED,
            XButtonVariant.FILLED,
            XButtonVariant.TEXT,
            XButtonVariant.LINK,
        )
        normal = QHBoxLayout()
        for variant in variants:
            normal.addWidget(XPushButton(variant.value.title(), variant=variant))
        normal.addStretch()
        body.addLayout(normal)

        disabled = QHBoxLayout()
        for variant in variants:
            disabled.addWidget(XPushButton(
                f"{variant.value.title()} disabled",
                variant=variant,
                disabled=True,
            ))
        disabled.addStretch()
        body.addLayout(disabled)

        colors = QHBoxLayout()
        for color in (XColor.SUCCESS, XColor.WARNING, XColor.DANGER, XColor.SECONDARY):
            colors.addWidget(XPushButton(color.value.title(), color=color, variant=XButtonVariant.OUTLINED))
        colors.addStretch()
        body.addLayout(colors)
        card.addLayout(body)
        root.addWidget(card)

    def _build_list(self, root):
        card = XHeaderCard("列表 List")
        view = XListView(show_border=True)
        model = QStandardItemModel()
        rows = (
            ("Design tokens", "Semantic color and spacing", [XListBadge("Core", XColor.PRIMARY)]),
            ("Compact controls", "28px / 32px heights", [XListBadge("New", XColor.SUCCESS)]),
            ("Dark algorithm", "Ant Design 5 palette", [XListBadge("Dark", XColor.SECONDARY)]),
        )
        for title, subtitle, badges in rows:
            item = QStandardItem(title)
            item.setEditable(False)
            item.setData(subtitle, XListItemRole.SUBTITLE)
            item.setData(badges, XListItemRole.BADGES)
            item.setData(IconName.FILE, XListItemRole.TRAILING_ICON)
            model.appendRow(item)
        view.setModel(model)
        view.set_icon_size(18)
        view.setMinimumHeight(190)
        view.selectionModel().select(
            model.index(0, 0),
            QItemSelectionModel.Select,
        )
        card.addWidget(view)
        root.addWidget(card)

    def _build_icons(self, root):
        card = XHeaderCard("图标 Icons")
        body = QHBoxLayout()
        body.setSpacing(18)
        for label, color in ICON_COLORS:
            item = QVBoxLayout()
            icon_label = QLabel()
            icon_label.setFixedSize(QSize(28, 28))
            icon_label.setAlignment(Qt.AlignCenter)
            self._icon_labels.append((icon_label, color))
            name = XLabel(label, style=XLabel.Style.SECONDARY, size=10)
            name.setAlignment(Qt.AlignCenter)
            item.addWidget(icon_label, alignment=Qt.AlignCenter)
            item.addWidget(name)
            body.addLayout(item)
        body.addStretch()
        card.addLayout(body)
        root.addWidget(card)

    def _refresh_tokens(self, *args):
        if self._theme_label is not None:
            self._theme_label.setText("Dark" if theme_manager.is_dark else "Light")
        if self._dpr_label is not None:
            self._dpr_label.setText(f"DPR {self.devicePixelRatioF():.2f}")

        border = theme_manager.semantic_color("border.default", theme_manager.color("border.default"))
        for swatch, family, step in self._swatches:
            color = theme_manager.palette_color(family, step, theme_manager.color("fill.track"))
            swatch.setStyleSheet(
                f"QFrame {{ background-color: {color}; border: 1px solid {border}; border-radius: 4px; }}"
            )

        for swatch, value_label, name in self._semantic_swatches:
            color = theme_manager.semantic_color(name, theme_manager.color("bg.surface"))
            swatch.setStyleSheet(
                f"QFrame {{ background-color: {color}; border: 1px solid {border}; border-radius: 4px; }}"
            )
            value_label.setText(str(color).upper())
            value_label.setStyleSheet(f"color: {theme_manager.color('text.secondary')}; font-size: 10px;")

        for swatch, value_label, token in self._layer_swatches:
            color = theme_manager.semantic_color(token, theme_manager.color("bg.surface"))
            swatch.setStyleSheet(
                f"QFrame {{ background-color: {color}; border: 1px solid {border}; border-radius: 6px; }}"
            )
            value_label.setText(str(color).upper())
            value_label.setStyleSheet(f"color: {theme_manager.color('text.secondary')}; font-size: 10px;")

        for bar in self.findChildren(QFrame):
            if bar.property("tokenBar"):
                bar.setStyleSheet(
                    f"QFrame {{ background-color: {theme_manager.color('primary')}; border: none; border-radius: 2px; }}"
                )

        for icon_label, color in self._icon_labels:
            icon_label.setPixmap(XIcon(IconName.HOME, color=color, size=24).pixmap(target=self))

    def showEvent(self, event):
        super().showEvent(event)
        self._refresh_tokens()


def main():
    app = QApplication(sys.argv)
    theme_manager.set_theme("light", animate=False)
    window = DesignSystemPreview()
    window.show()
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
