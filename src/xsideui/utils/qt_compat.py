"""Qt 兼容模块

处理 PySide2 和 PySide6 的兼容性
"""

import sys
import importlib

# PySide6 6.8 在连续星号导入 QtCore / QtGui / QtWidgets 时会崩溃（access violation），
# 这里改为逐模块复制公开名字，对外行为与星号导入一致。
try:
    import PySide6.QtCore as _QtCore
    import PySide6.QtGui as _QtGui
    import PySide6.QtWidgets as _QtWidgets
    import PySide6.QtSvg as _QtSvg
    QT_VERSION = 6
    QT_MODULE = "PySide6"
except ImportError:
    try:
        import PySide2.QtCore as _QtCore
        import PySide2.QtGui as _QtGui
        import PySide2.QtWidgets as _QtWidgets
        import PySide2.QtSvg as _QtSvg
        QT_VERSION = 2
        QT_MODULE = "PySide2"
    except ImportError:
        raise ImportError("Neither PySide6 nor PySide2 is installed")

_QT_MODULES = (_QtCore, _QtGui, _QtWidgets, _QtSvg)
for _module in _QT_MODULES:
    for _name in dir(_module):
        if not _name.startswith("_"):
            globals()[_name] = getattr(_module, _name)

# 导入 QEvent 用于事件类型判断
QEvent = _QtCore.QEvent

# Qt6 将 Qt.ImMicroFocus 重命名为 Qt.ImCursorRectangle
IM_CURSOR_RECTANGLE = getattr(Qt, "ImCursorRectangle", getattr(Qt, "ImMicroFocus", None))


def safe_translate(context: str, text: str) -> str:
    """跨版本兼容的翻译函数"""
    try:
        # 尝试标准调用 (PySide6)
        res = QCoreApplication.translate(context, text)
    except TypeError:
        # 回退到字节调用 (PySide2)
        res = QCoreApplication.translate(context.encode('utf-8'), text.encode('utf-8'))

    # 统一确保返回 str
    if isinstance(res, (bytes, bytearray)):
        return res.decode('utf-8')
    return res







def get_qt_module():
    """获取当前使用的 Qt 模块"""
    return QT_MODULE


def exec_app(app):
    """兼容 PySide2 和 PySide6 的应用程序执行方法
    
    Args:
        app: QApplication 实例
    """
    if hasattr(app, 'exec'):
        return app.exec()
    return app.exec_()

def get_text_width(font_metrics, text: str) -> int:
    """获取文本宽度（兼容 PySide2 和 PySide6）"""
    if hasattr(font_metrics, 'horizontalAdvance'):
        return font_metrics.horizontalAdvance(text)
    return font_metrics.width(text)


def mouse_pos(event):
    """鼠标事件本地坐标（Qt6 用 position()，Qt5 用 pos()）"""
    position = getattr(event, "position", None)
    if position is not None:
        point = position()
        return point.toPoint() if hasattr(point, "toPoint") else point
    return event.pos()


def mouse_global_pos(event):
    """鼠标事件全局坐标（Qt6 用 globalPosition()，Qt5 用 globalPos()）"""
    global_position = getattr(event, "globalPosition", None)
    if global_position is not None:
        point = global_position()
        return point.toPoint() if hasattr(point, "toPoint") else point
    return event.globalPos()


def exec_dialog(dialog):
    """执行对话框（Qt6 用 exec()，Qt5 回退 exec_()）"""
    if hasattr(dialog, "exec"):
        return dialog.exec()
    return dialog.exec_()


def exec_menu(menu, *args):
    """执行菜单（Qt6 用 exec()，Qt5 回退 exec_()）"""
    if hasattr(menu, "exec"):
        return menu.exec(*args)
    return menu.exec_(*args)



class FontHelper:
    @staticmethod
    def set_weight(font: QFont, weight: int):
        """兼容 PySide2 和 PySide6 的字重设置"""
        try:
            # PySide6 强制要求枚举
            if hasattr(QFont, "Weight") and isinstance(QFont.Weight, type(QFont.Weight)):
                font.setWeight(QFont.Weight(weight))
            else:
                # 某些老版本环境处理
                font.setWeight(weight)
        except (TypeError, AttributeError):
            # 兜底 PySide2，直接传 int
            font.setWeight(weight)


def set_selection_rect_visible(widget, visible: bool):
    """兼容 PySide2 和 PySide6 的选择矩形可见性设置

    Args:
        widget: QAbstractItemView 子类实例
        visible: 是否显示选择矩形
    """
    if hasattr(widget, 'setSelectionRectVisible'):
        # PySide6
        widget.setSelectionRectVisible(visible)
    # PySide2 不支持此方法，静默忽略


def get_font_families():
    """跨版本获取系统可用字体族列表

    PySide2 通过实例调用 ``families()``，PySide6 只提供静态方法。
    """
    try:
        return QFontDatabase().families()
    except TypeError:
        return QFontDatabase.families()


def get_translations_path():
    """跨版本获取 Qt 内置翻译目录，失败时返回 None"""
    try:
        location = getattr(QLibraryInfo, "TranslationsPath", None)
        if location is None:
            location = QLibraryInfo.LibraryPath.TranslationsPath
        path_fn = getattr(QLibraryInfo, "path", None) or getattr(QLibraryInfo, "location", None)
        if path_fn is None:
            return None
        return path_fn(location)
    except Exception:
        return None


# 获取所有导入的名称
_locals = locals()
__all__ = [name for name in _locals if not name.startswith('_')]
__all__.extend([
    'QT_VERSION', 'QT_MODULE', 'get_qt_module', 'set_font_families', 'set_font_weight',
    'exec_app', 'get_font_families', 'get_translations_path', 'IM_CURSOR_RECTANGLE',
])
