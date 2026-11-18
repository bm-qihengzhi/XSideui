"""Theme type definitions."""

from enum import Enum


class ThemeType(Enum):
    """Theme types."""

    LIGHT = "light"
    DARK = "dark"


__all__ = ["ThemeType"]
