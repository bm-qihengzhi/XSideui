# XSideUI 2.1.9

2.1.9 聚焦于 XComboBox 弹出异常的根因修复：关闭 Qt 内置的组合框弹出滚动动画，同时保留弹层与输入框之间的 6px 间距。

> 2.1.x 不包含破坏性 API 变更，可从 2.0.x / 2.1.x 直接升级。2.0.x → 2.1.8 的完整变更见 [RELEASE_NOTES_2.1.8.md](RELEASE_NOTES_2.1.8.md) 与 `update.md`。

## 修复内容

- **去掉 Qt 自带的组合框弹出动画**：Windows 下 `Qt.UI_AnimateCombo` 默认开启，`QComboBox::showPopup()` 内部会执行 150ms `qScrollEffect` 滚动动画，与自绘圆角/透明弹层叠加时会出现闪烁、残影等异常。现在 XComboBox 在 `super().showPopup()` 期间临时关闭该效果，并在 `finally` 中恢复为调用前状态（不影响应用内其他控件，也不改变调用方原本的设置）
- **保留 6px 弹层间距**：
  - 普通下拉弹层：显示后继续下移 6px（保持原有视觉间距）
  - 搜索补全弹层：原来通过 `QTimer.singleShot(0, ...)` 延迟一帧再下移 6px，会出现先显示一帧再跳动的现象；改为在 `QEvent.Show` 中同步下移 6px，保持间距且不再跳动

## 验证

- 真实 Windows 平台（PySide6 6.8.3）：确认 `Qt.UI_AnimateCombo` 初始为 `True`，`showPopup()` 结束后恢复为 `True`；普通弹层与搜索弹层的 6px 偏移均生效，搜索弹层没有延迟跳动
- 自动化冒烟测试 `tools/compat_smoke.py`（离屏 `QT_QPA_PLATFORM=offscreen`）双环境通过：
  - Python 3.12.13 + PySide6 6.8.3
  - Python 3.8.10 + PySide6 6.6.3

## 升级说明

- 无破坏性 API 变更，直接升级依赖版本即可。
- 若仍希望保留系统/应用级组合框动画，可在升级后自行 `QApplication.setEffectEnabled(Qt.UI_AnimateCombo, True)` —— XComboBox 仅在自身弹出期间临时关闭，不会永久修改全局设置。

## 产物

- `dist/xsideui-2.1.9-py3-none-any.whl`
- `dist/xsideui-2.1.9.tar.gz`
