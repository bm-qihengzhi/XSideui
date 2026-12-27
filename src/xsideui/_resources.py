"""包内数据资源读取（仅依赖标准库，禁止在此引入 Qt）。

兼容两种安装形态：
- 真实目录：直接走文件路径；
- zipimport（如 BmScriptsBox 的 _pure_packages.zip）：用进程级缓存的
  单个 ZipFile 句柄直读。

不要用 importlib.resources 读包内数据：它在 zip 包上每读一个资源都会
重建 zipfile.Path 的完整目录索引（解析 TOC + 逐条目构建 ancestry），
zip 内条目多时单次读取要几十毫秒（BmScriptsBox 实测 41 个资源 ~1 秒），
单句柄直读首次 ~8ms、后续 <1ms。
"""
import threading
import zipfile
from pathlib import Path
from typing import List, Optional

_PKG_TOP = 'xsideui'

_zip_path: Optional[str] = None
_zip_checked = False
_zip_handle: Optional[zipfile.ZipFile] = None
_zip_lock = threading.Lock()


def _detect_zip() -> Optional[str]:
    """返回 xsideui 所在 zip 的路径；真实目录安装返回 None。"""
    global _zip_path, _zip_checked
    if _zip_checked:
        return _zip_path
    _zip_checked = True
    # zipimporter 的 __file__ 分隔符随平台（Windows 是反斜杠），统一归一化
    file = globals()['__file__'].replace('\\', '/')
    marker = f'{_PKG_TOP}/'
    idx = file.rfind(marker)
    if idx > 0:
        prefix = file[:idx].rstrip('/')
        if prefix.lower().endswith('.zip'):
            _zip_path = prefix
    return _zip_path


def _handle() -> Optional[zipfile.ZipFile]:
    zip_path = _detect_zip()
    if zip_path is None:
        return None
    global _zip_handle
    if _zip_handle is None:
        with _zip_lock:
            if _zip_handle is None:
                _zip_handle = zipfile.ZipFile(zip_path)
    return _zip_handle


def _base_dir() -> Path:
    """真实目录安装时的 xsideui 包根目录。"""
    return Path(__file__).resolve().parent


def read_bytes(relpath: str) -> bytes:
    """读取包内二进制资源。relpath 相对包根，如 'theme/qss/label.qss'。

    失败抛 FileNotFoundError / OSError / KeyError。
    """
    zf = _handle()
    if zf is not None:
        with _zip_lock:
            return zf.read(f'{_PKG_TOP}/{relpath}')
    return (_base_dir() / relpath).read_bytes()


def read_text(relpath: str) -> str:
    """读取包内文本资源（UTF-8）。"""
    return read_bytes(relpath).decode('utf-8')


def exists(relpath: str) -> bool:
    """判断包内资源是否存在。"""
    zf = _handle()
    if zf is not None:
        with _zip_lock:
            try:
                zf.getinfo(f'{_PKG_TOP}/{relpath}')
                return True
            except KeyError:
                return False
    return (_base_dir() / relpath).exists()


def list_files(relpath: str, suffix: str = '') -> list:
    """列出包内子目录下的文件名（不含子目录路径），可按后缀过滤。"""
    zf = _handle()
    if zf is not None:
        prefix = f'{_PKG_TOP}/{relpath}/'
        with _zip_lock:
            names = [n[len(prefix):] for n in zf.namelist()
                     if n.startswith(prefix) and '/' not in n[len(prefix):]]
    else:
        base = _base_dir() / relpath
        names = [p.name for p in base.iterdir() if p.is_file()]
    if suffix:
        names = [n for n in names if n.endswith(suffix)]
    return sorted(names)
