from ..utils.qt_compat import QGroupBox, Qt, QEvent, QStyle, QStyleOptionGroupBox, QRectF
from ..utils.border import XBorderOverlay, theme_radius
from ..theme import theme_manager
from ..i18n import XI18N
from ..utils.background import BackgroundMixin

class XGroupBox(QGroupBox, BackgroundMixin):
    """组框组件"""
    
    def __init__(
        self,
        title: str = "",
        parent=None,
        background=None
    ):
        """初始化分组框组件。

            Args:
                title: 分组框顶部的标题文本。
                parent: 父级组件。
            """
        super().__init__(title, parent)
        self.setObjectName("xgroupbox")
        self._text_key =title
        self.retranslateUi()
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._border_overlay = XBorderOverlay(
            self,
            radius=theme_radius("m"),
            color=lambda: theme_manager.color("border.default"),
            gap=self._border_gap,
            top_inset=self._border_top_inset,
        )
        self._init_background(background, self, "QGroupBox#xgroupbox")

    def _title_rect(self):
        try:
            option = QStyleOptionGroupBox()
            self.initStyleOption(option)
            return self.style().subControlRect(
                QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxLabel, self
            )
        except Exception:
            return None

    def _border_gap(self):
        """标题区域在边框上留出的缺口"""
        rect = self._title_rect()
        if rect is not None and rect.isValid():
            return QRectF(rect.adjusted(-4, -2, 4, 2))
        return None

    def _border_top_inset(self):
        """让顶边穿过标题文字中心，避免标题整体落在边线下方"""
        if not self.title():
            return 0
        rect = self._title_rect()
        if rect is not None and rect.isValid():
            return rect.center().y()
        return 0

    def retranslateUi(self):
        """当语言切换或文本更新时调用"""
        if not self._text_key:
            super().setTitle('')
            if hasattr(self, '_border_overlay'):
                self._border_overlay.update()
            return
        translated = XI18N.x_tr(self._text_key)
        super().setTitle(translated)
        if hasattr(self, '_border_overlay'):
            self._border_overlay.update()

    def changeEvent(self, event):
        """显式捕获事件，确保 Mixin 的逻辑被执行"""
        if event.type() == QEvent.LanguageChange:
            # 强制触发刷新
            self.retranslateUi()
        super().changeEvent(event)