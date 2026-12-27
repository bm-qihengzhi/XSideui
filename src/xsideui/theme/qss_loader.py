"""
样式文件加载器（优化版）
QSS File Loader (Optimized)

直接加载和管理 QSS 样式文件，使用更高效的变量替换
"""

import os
import re
from typing import Dict

from .. import _resources
from .thmem_config import ThemeConfig

# 资源子包名：用 __name__ 推导（zipimport 环境下 __package__ 可能为 None）
_RESOURCES_PKG = __name__.rsplit('.', 1)[0]

# 内置 QSS 文件清单（包目录无法枚举时的最后兜底）
_QSS_FILES = (
    'avatar.qss', 'card.qss', 'carousel.qss', 'checkbox.qss',
    'codeblock.qss', 'collapse.qss', 'combobox.qss', 'dialog.qss',
    'divider.qss', 'groupbox.qss', 'label.qss', 'lineedit.qss',
    'listview.qss', 'listwidget.qss', 'loading_mask.qss', 'menu.qss',
    'navbar.qss', 'navtree.qss', 'notification.qss', 'pagination.qss',
    'popover.qss', 'progressbar.qss', 'pushbutton.qss', 'qdateedit.qss',
    'qdatetimeedit.qss', 'qtimeedit.qss', 'radio.qss', 'scrollarea.qss',
    'scrollbar.qss', 'spinbox.qss', 'tablewidget.qss', 'tabwidget.qss', 'text_edit.qss',
    'title_bar.qss', 'upload.qss', 'widget.qss',
)


def _list_qss_files(pkg: str) -> list:
    """枚举包内 QSS 文件；包目录无法枚举时回退到内置清单"""
    # pkg 形如 "xsideui.theme.qss"，取相对包根的子目录名
    rel_dir = pkg.rsplit('.', 1)[-1]
    try:
        files = _resources.list_files(f'theme/{rel_dir}', '.qss')
        return files if files else list(_QSS_FILES)
    except (FileNotFoundError, OSError):
        return list(_QSS_FILES)


class QSSLoader:
    """QSS 文件加载器（优化版）
    
    优化策略：
    1. 使用正则表达式一次性替换所有变量
    2. 使用更高效的缓存键生成
    3. 预编译正则表达式
    """
    
    def __init__(self, qss_dir: str = None):
        """初始化 QSS 加载器
        
        Args:
            qss_dir: QSS 文件目录，如果为 None 则使用默认目录
        """
        if qss_dir is None:
            self._qss_dir = None  # 改为 None，使用时再决定从哪里读
        else:
            self._qss_dir = qss_dir

        self._cache = {}
        
        # 预编译变量匹配正则
        self._var_pattern = re.compile(r'\{(\w+)\}')
    
    def load(self, qss_file: str, variables: Dict[str, str] = None) -> str:
        """加载 QSS 文件
        
        Args:
            qss_file: QSS 文件名（如 "label.qss"）
            variables: 变量字典（如 {"primary_color": "#165DFF"}）
            
        Returns:
            QSS 样式字符串
        """

        
        # 检查缓存
        cache_key = self._make_cache_key(qss_file, variables)
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        if self._qss_dir:
            file_path = os.path.join(self._qss_dir, qss_file)
            with open(file_path, 'r', encoding='utf-8') as f:
                qss = f.read()
        else:
            qss = _resources.read_text(f'theme/qss/{qss_file}')
        
        # 替换变量（使用正则表达式一次性替换）
        if variables:
            qss = self._var_pattern.sub(
                lambda m: variables.get(m.group(1), m.group(0)),
                qss
            )
        
        # 缓存结果
        self._cache[cache_key] = qss
        
        return qss

    
    def load_theme_stylesheet(self, theme_config: ThemeConfig, button_combos=None) -> str:
        """加载主题样式表
        
        Args:
            theme_config: 主题配置
            button_combos: 可选，实际使用到的 (variant, color) 集合；传入时只保留
                对应按钮规则，减少 Qt 每次 repolish 的规则匹配量。None 表示完整输出。
            
        Returns:
            完整的主题 QSS 样式字符串
        """
        # 先查缓存：命中时无需重建整套变量（约 14-20ms）
        cache_source = repr((
            theme_config.name,
            theme_config.seed,
            theme_config.fonts,
            theme_config.spacing,
            theme_config.height,
            theme_config.border_radius,
            theme_config.border_width,
            theme_config.opacity,
            theme_config.shadow,
            theme_config.palette,
            theme_config.semantic,
            theme_config.components,
        ))
        combo_key = ""
        if button_combos is not None:
            combo_key = ":" + ",".join(
                sorted(f"{v}/{c}" for v, c in set(button_combos))
            )
        cache_key = f"theme:{theme_config.name}:{hash(cache_source)}{combo_key}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        # 准备颜色变量
        seed = theme_config.seed or {}
        variables = {
            "primary": seed.get("primary", ""),
            "success": seed.get("success", ""),
            "warning": seed.get("warning", ""),
            "danger": seed.get("danger", ""),
            "info": seed.get("info", ""),
            "link": seed.get("link", ""),
            "transparent": "transparent",
            "weight_medium": "500",
        }
        
        # 色板变量：primary_1 ... primary_10
        for family, colors in (theme_config.palette or {}).items():
            for index, value in enumerate(colors, 1):
                variables[f"{family}_{index}"] = value

        # 交互状态 token：由明暗色板推导，QSS 不直接猜测色板序号。
        is_dark = str(getattr(theme_config.theme_type, "value", theme_config.theme_type)) == "dark"
        for family, palette_family in (
            ("primary", "primary"),
            ("success", "success"),
            ("warning", "warning"),
            ("danger", "error"),
            ("error", "error"),
            ("info", "info"),
        ):
            colors = theme_config.palette.get(palette_family) if theme_config.palette else None
            if not colors or len(colors) < 10:
                continue
            if is_dark:
                hover, active, text_hover = colors[6], colors[4], colors[7]
                bg, bg_hover, disabled = colors[2], colors[3], colors[2]
            elif family in ("danger", "error"):
                hover, active, text_hover = colors[3], colors[5], colors[3]
                bg, bg_hover, disabled = colors[0], colors[1], colors[2]
            else:
                hover, active, text_hover = colors[4], colors[6], colors[4]
                bg, bg_hover, disabled = colors[0], colors[1], colors[2]
            variables[f"{family}_hover"] = hover
            variables[f"{family}_active"] = active
            variables[f"{family}_text_hover"] = text_hover
            variables[f"{family}_bg"] = bg
            variables[f"{family}_bg_hover"] = bg_hover
            variables[f"{family}_disabled"] = disabled
            variables[f"{family}_disabled_text"] = (
                (theme_config.semantic or {}).get("text.disabled", disabled) if is_dark else disabled
            )

        # 语义色变量：text.primary -> text_primary
        for name, value in (theme_config.semantic or {}).items():
            key = self._normalize_token_name(name)
            variables[key] = value
            variables[f"semantic_{key}"] = value

        # 组件 token：button.height -> button_height
        for component, tokens in (theme_config.components or {}).items():
            if not isinstance(tokens, dict):
                continue
            for name, value in self._flatten_tokens(component, tokens):
                variables[name] = str(value)

        # 添加带透明度的颜色变量
        if theme_config.fonts:
            variables.update({f"font_{k}": v for k, v in theme_config.fonts.items()})
        
        # 添加间距变量
        if theme_config.spacing:
            variables.update({f"spacing_{k}": v for k, v in theme_config.spacing.items()})
        
        # 添加高度变量
        if theme_config.height:
            variables.update({f"height_{k}": v for k, v in theme_config.height.items()})
        
        # 添加圆角变量
        if theme_config.border_radius:
            variables.update({f"radius_{k}": v for k, v in theme_config.border_radius.items()})
        
        # 添加边框宽度变量
        if theme_config.border_width:
            variables.update({f"border_{k}": v for k, v in theme_config.border_width.items()})
        
        # 添加透明度变量
        if theme_config.opacity:
            variables.update({f"opacity_{k}": v for k, v in theme_config.opacity.items()})
        
        # 添加阴影变量
        if theme_config.shadow:
            variables.update({f"shadow_{k}": v for k, v in theme_config.shadow.items()})
        
        # 加载所有 QSS 文件
        qss_parts = []

        if self._qss_dir:
            qss_files = sorted(f for f in os.listdir(self._qss_dir) if f.endswith('.qss'))
        else:
            qss_files = sorted(_list_qss_files(f"{_RESOURCES_PKG}.qss"))

        # 检查 base.qss
        if 'base.qss' in qss_files:
            base_qss = self.load("base.qss", variables)
            qss_parts.append(base_qss)

        for filename in qss_files:
            if filename not in ["base.qss", "theme.qss"]:
                component_qss = self.load(filename, variables)
                if filename == "pushbutton.qss" and button_combos is not None:
                    component_qss = self._prune_pushbutton_qss(component_qss, button_combos)
                qss_parts.append(component_qss)
        
        # 合并并缓存
        result = "\n".join(qss_parts)
        self._cache[cache_key] = result
        
        return result

    _QSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
    _PB_ATTR_RE = re.compile(r'\[(color|variant)="([^"]+)"\]')

    @classmethod
    def _prune_pushbutton_qss(cls, css: str, button_combos) -> str:
        """按实际使用的 (variant, color) 组合裁剪按钮规则。

        仅移除带未使用 color/variant 属性的规则，无属性规则（尺寸、圆角、
        拼接位置等）全部保留，输出与完整规则等价。
        """
        combos = set(button_combos)
        variants = {v for v, _ in combos}
        colors = {c for _, c in combos}
        text = cls._QSS_COMMENT_RE.sub("", css)
        out = []
        for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
            raw_sel, body = match.group(1), match.group(2)
            kept = []
            for sel in raw_sel.split(","):
                sel = " ".join(sel.split())
                if not sel:
                    continue
                attrs = dict(cls._PB_ATTR_RE.findall(sel))
                color = attrs.get("color")
                variant = attrs.get("variant")
                if color is not None and variant is not None:
                    if (variant, color) not in combos:
                        continue
                elif variant is not None:
                    if variant not in variants:
                        continue
                elif color is not None:
                    if color not in colors:
                        continue
                kept.append(sel)
            if kept:
                out.append(",\n".join(kept) + " {" + body + "}")
        return "\n".join(out)
    
    @staticmethod
    def _normalize_token_name(value) -> str:
        """把 text.primary / fill.selectedHover 统一为 QSS 变量名。"""
        name = str(value).strip().replace(".", "_")
        name = re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name).lower()
        return re.sub(r"_+", "_", name)

    @classmethod
    def _flatten_tokens(cls, prefix: str, tokens: Dict) -> list:
        """递归展开组件 token，支持嵌套组件配置。"""
        flattened = []
        for key, value in tokens.items():
            name = cls._normalize_token_name(f"{prefix}_{key}")
            if isinstance(value, dict):
                flattened.extend(cls._flatten_tokens(name, value))
            else:
                flattened.append((name, value))
        return flattened

    def _make_cache_key(self, qss_file: str, variables: Dict[str, str] = None) -> str:
        """生成缓存键（优化版）
        
        Args:
            qss_file: QSS 文件名
            variables: 变量字典
            
        Returns:
            缓存键字符串
        """
        if not variables:
            return qss_file
        
        # 使用 frozenset 代替 tuple(sorted())，更高效
        vars_hash = hash(frozenset(variables.items()))
        return f"{qss_file}:{vars_hash}"
    
    def clear_cache(self):
        """清除缓存"""
        self._cache.clear()
    
    def invalidate_theme(self, theme_name: str = None):
        """使主题样式缓存失效

        Args:
            theme_name: 主题名称；为 None 时清除所有主题缓存
        """
        prefix = f"theme:{theme_name}:" if theme_name else "theme:"
        keys_to_remove = [k for k in self._cache.keys() if k.startswith(prefix)]
        for key in keys_to_remove:
            del self._cache[key]


# 全局实例
qss_loader = QSSLoader()
