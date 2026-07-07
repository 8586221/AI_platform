# 驱10 UI 自动化工程说明

## 1. 目标

本工程用于承载驱10 Windows 客户端的 UI 自动化测试，首批实现以下内容：

1. 页面对象模型
2. 软件管理核心业务流
3. 日常回归冒烟用例
4. 可替换为真实 pywinauto 适配器的自动化骨架

## 2. 目录说明

1. config：环境配置样例
2. pages：页面对象
3. workflows：业务流程封装
4. tests：测试用例

## 3. 安装依赖

```powershell
python -m pip install -r automation/requirements.txt
```

## 4. 执行方式

当前这条命令只会执行本地假驱动单测，用于校验脚本结构，不会真的跑安装、诊断、卸载：

```powershell
python -m pytest automation/tests -q
```

如需按日常核心顺序执行真实桌面 UI 流程，默认顺序为“安装 -> 全面诊断 -> 卸载”，默认跳过驱动扫描：

```powershell
python -m automation.run_core_flows --config automation/config/desktop_settings.example.yaml --flow daily_smoke
```

如果需要把“驱动管理 -> 立即扫描”插入到卸载前，再执行：

```powershell
python -m automation.run_core_flows --config automation/config/desktop_settings.example.yaml --flow daily_smoke --include-driver-scan
```

如需单独执行真实桌面 UI 核心流程：

```powershell
python -m automation.run_core_flows --config automation/config/desktop_settings.example.yaml --flow install
python -m automation.run_core_flows --config automation/config/desktop_settings.example.yaml --flow diagnosis_scan
python -m automation.run_core_flows --config automation/config/desktop_settings.example.yaml --flow driver_scan
python -m automation.run_core_flows --config automation/config/desktop_settings.example.yaml --flow uninstall
```

如果安装器是自绘界面，优先在 [automation/config/desktop_settings.example.yaml](automation/config/desktop_settings.example.yaml) 的 `fallback_clicks` 里配置按钮的窗口内坐标。脚本会按顺序尝试：文本点击 -> 窗口内像素坐标点击 -> 相对坐标点击 -> `Enter` 键回退。

## 5. 接入真实客户端的步骤

1. 复制 automation/config/settings.example.yaml 为本地环境配置文件。
2. 在页面对象中补充真实窗口标题和控件 locator。
3. 将测试中的 FakeAppDriver 替换为 PywinautoAppDriver。
4. 在测试环境准备可用账号、安装包和测试数据。

## 6. 当前交付边界

当前仓库没有真实客户端代码或安装包，因此本工程默认提供：

1. 可运行的流程逻辑测试
2. 面向真实桌面自动化的代码结构
3. 针对 PRD 主流程的首批自动化用例样例

后续如果接入真实安装包，可在不改测试设计的前提下，逐步补齐 locator 和启动参数。

## 7. 已接入的核心流程

基于 docs/测试记录 中的窗口信息，已新增以下真实桌面自动化流程骨架：

1. 安装流程：安装窗口 -> 立即安装 -> 立即体验 -> 校验主程序窗口
2. 全面诊断扫描流程：主程序 -> 立即诊断 -> 等待扫描完成标识 -> 校验主程序仍存在
3. 驱动安装扫描流程：主程序 -> 驱动管理 -> 立即扫描 -> 等待扫描完成标识
4. 卸载流程：卸载窗口 -> 卸载 -> 强制卸载确认 -> 有缘再见

如果按钮文本或扫描完成标识与测试机不完全一致，优先修改 desktop_settings 配置，不要直接改 workflow 逻辑。