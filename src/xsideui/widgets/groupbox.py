from ..utils.qt_compat import QGroupBox, Qt, QEvent, QStyle, QStyleOptionGroupBox, QRectF
from ..utils.border import XBorderOverlay, theme_radius
from ..theme import theme_manager
from ..i18n import XI18N

class XGroupBox(QGroupBox):
    """组框组件"""
    
    def __init__(
        self,
        title: str = "",
        parent=None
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
            color=lambda: theme_manager.colors.border,
            gap=self._border_gap,
        )

    def _border_gap(self):
        """标题区域在边框上留出的缺口"""
        try:
            option = QStyleOptionGroupBox()
            self.initStyleOption(option)
            rect = self.style().subControlRect(
                QStyle.CC_GroupBox, option, QStyle.SC_GroupBoxLabel, self
            )
            if rect.isValid():
                return QRectF(rect.adjusted(-4, -2, 4, 2))
        except Exception:
            pass
        return None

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