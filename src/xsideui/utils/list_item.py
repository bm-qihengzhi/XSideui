"""列表项富内容协议与徽章数据。"""

from dataclasses import dataclass
from typing import Union

from ..utils.qt_compat import Qt
from ..xenum import XColor


class XListItemRole:
    """XListView / XListWidget 共用的富内容角色。

    这些角色从 Qt.UserRole + 1000 开始，避免与业务在 Qt.UserRole 上
    存放的 SearchItem 等数据冲突。
    """

    SUBTITLE = Qt.UserRole + 1000
    DESCRIPTION = Qt.UserRole + 1001
    BADGES = Qt.UserRole + 1002
    TRAILING_ICON = Qt.UserRole + 1003


@dataclass(frozen=True)
class XListBadge:
    """列表项徽章。"""

    text: str
    color: Union[XColor, str] = XColor.PRIMARY


DEFAULT_ROW_HEIGHTS = {
    "single": 48,
    "subtitle": 64,
    "description": 80,
}


def normalize_row_heights(value=None) -> dict:
    """规范化行高配置。支持 int、三元组或字典。"""
    result = dict(DEFAULT_ROW_HEIGHTS)
    if value is None:
        return result
    if isinstance(value, dict):
        for key in result:
            if key in value and value[key] is not None:
                result[key] = max(1, int(value[key]))
        return result
    if isinstance(value, (tuple, list)):
        values = list(value)
        for key, item in zip(("single", "subtitle", "description"), values):
            if item is not None:
                result[key] = max(1, int(item))
        return result
    fixed = max(1, int(value))
    return {key: fixed for key in result}


__all__ = [
    "XListItemRole",
    "XListBadge",
    "DEFAULT_ROW_HEIGHTS",
    "normalize_row_heights",
]
