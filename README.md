# 移动端研发自测与多端云真机测试平台

一个面向测试开发岗位的轻量级设备云平台，用来解决团队测试机有限、设备占用不透明、重复安装包和冒烟验证耗时的问题。

![平台预览](docs/assets/pipeline-ui-preview.png)

## 项目定位

平台统一接入 Android、iOS、HarmonyOS 测试设备，提供设备发现、预约占用、代码构建、安装包管理、远程截图、日志采集和自动化冒烟任务。个人电脑没有真实设备时，会自动启用 mock 设备，方便演示完整流程。

## 这项目到底能不能直接用“虚拟机”测试

可以，但要分清两种情况：

- **可以直接演示**：如果你没开真机或模拟器，平台会自动切到 `mock` 演示设备，页面、预约、截图、日志、流水线都能跑通。
- **可以接入模拟器**：如果你本机已经启动了 Android Emulator 或 iOS Simulator，平台可以自动识别并把它们当成设备来用。
- **现在还不是完整的“平台自己拉起虚拟机”**：当前版本更像研发自测验收工具，核心能力是接管已经存在的设备/模拟器，执行构建、安装、冒烟和采集日志。你也可以在流水线里填一个模拟器启动命令，但它不是商业云真机那种完整机房调度系统。

一句话：**能不用真机，能用模拟器，但平台重点是“接入和验收”，不是“替你凭空创建机房虚拟机”。**

它的目标不是凭空增加测试机，而是把“代码改动后的自测验收”做成一条可复用流水线：

```text
选择设备/模拟器 -> 填写代码仓库与构建命令 -> 自动构建安装包 -> 安装到设备 -> 冒烟测试 -> 截图日志 -> 生成报告
```

## 核心能力

- 设备池管理：自动发现 Android 真机/模拟器、iOS 模拟器、HarmonyOS 设备。
- 设备预约：记录使用人、用途、预计释放时间，避免多人抢占同一台测试机。
- 远程操作：支持截图、安装包上传安装、日志采集。
- 自动化验收：内置移动端冒烟任务，输出步骤结果和日志摘要。
- 一键流水线：支持本地仓库路径、构建命令、产物匹配规则，自动完成构建、安装、冒烟、截图和日志采集。
- 多端适配：通过 Adapter 模式隔离 Android ADB、iOS simctl、HarmonyOS hdc 命令。

## 技术栈

- 后端：Python、FastAPI、Pydantic
- 设备控制：ADB、xcrun simctl、HDC
- 自动化：pytest，预留 uiautomator2/Appium 扩展点
- 前端：HTML、CSS、原生 JavaScript
- 数据：本地 JSON 状态文件，便于演示；可扩展 SQLite/MySQL

## 快速启动

```bash
cd /Users/chengxu/Desktop/mobile-device-cloud-platform
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010
```

打开：

```text
http://127.0.0.1:8010
```

## 一键验收演示

平台内置了一个 `demo_app`，可以直接用页面默认参数演示完整流水线：

```text
仓库路径：/Users/chengxu/Desktop/mobile-device-cloud-platform/demo_app
构建命令：python build_demo_app.py
产物匹配：dist/*.apk
包名：com.demo.app
```

真实 Android 项目可以替换为：

```text
仓库路径：你的 Android 工程目录
构建命令：./gradlew assembleDebug
产物匹配：app/build/outputs/apk/debug/*.apk
包名：真实应用包名
```

如果要启动 Android 模拟器，可以在“模拟器启动命令”里填写：

```text
emulator -avd Pixel_7_API_35
```

## 代码结构怎么看

你可以先按这个顺序读源码：

1. `app/main.py`：所有页面和 API 的入口。
2. `app/device_manager.py`：业务编排核心，负责设备管理、一键流水线和报告落盘。
3. `app/adapters/*.py`：不同平台设备控制适配层。
4. `app/templates/index.html` + `app/static/app.js` + `app/static/styles.css`：页面和交互。
5. `demo_app/build_demo_app.py`：演示用构建脚本。
6. `tests/test_device_manager.py`：核心逻辑单测。

## 每个脚本是干嘛的

### `app/main.py`
负责 Web 服务入口。

- `GET /` 打开页面
- `GET /api/devices` 查看设备列表
- `POST /api/devices/{device_id}/reserve` 预约设备
- `POST /api/devices/{device_id}/release` 释放设备
- `POST /api/devices/{device_id}/screenshot` 截图
- `POST /api/devices/{device_id}/install` 上传并安装包
- `POST /api/devices/{device_id}/logs` 采集日志
- `POST /api/jobs/smoke` 执行冒烟任务
- `POST /api/pipelines/run` 执行代码构建与一键验收流水线

### `app/device_manager.py`
这是整个项目的“调度中心”。

- 负责发现设备
- 负责预约和释放
- 负责调用适配器做截图、安装、日志采集
- 负责执行冒烟任务
- 负责跑“一键验收流水线”
- 负责把任务结果写进 `data/state.json` 和 `data/pipelines`

### `app/models.py`
定义数据结构。

- `Device`：设备信息
- `Job`：冒烟任务记录
- `PipelineRun`：一键验收流水线记录

### `app/adapters/base.py`
设备适配器基类。

- 定义统一接口：`discover / screenshot / install_app / collect_logs`
- 提供 `run_cmd()` 这类通用命令执行工具

### `app/adapters/android.py`
Android 适配器。

- 用 `adb devices -l` 发现设备
- 用 `adb install -r` 安装 APK
- 用 `screencap` 截图
- 用 `logcat -d` 采集日志

### `app/adapters/harmony.py`
HarmonyOS 适配器。

- 用 `hdc list targets` 发现设备
- 用 `hdc install` 安装包
- 用 `snapshot_display` 截图
- 用 `hilog -r` 采集日志

### `app/adapters/ios.py`
iOS 模拟器适配器。

- 用 `xcrun simctl` 发现模拟器
- 用 `simctl install` 安装 `.app`
- 用 `simctl io screenshot` 截图
- 用 `log show` 采集系统日志

### `app/adapters/mock.py`
演示用假设备。

- 没有真实设备时，用它保证页面能演示
- 截图会生成一个简单的 SVG 设备预览图
- 日志会返回几行模拟内容

### `app/templates/index.html`
页面结构。

- 设备池
- 当前选中设备
- 预约设备
- 安装包上传
- 自动化验收
- 代码构建与一键验收
- 操作台和执行记录

### `app/static/app.js`
页面交互逻辑。

- 拉设备列表
- 点击设备卡片切换当前设备
- 调接口预约/释放
- 调接口截图/采集日志/上传安装包
- 提交一键验收流水线
- 刷新任务记录和流水线记录

### `app/static/styles.css`
页面样式。

- 控制顶部导航、设备卡片、右侧操作区、流水线列表的布局
- 负责让页面看起来像内部工具而不是演示页

### `demo_app/build_demo_app.py`
演示构建脚本。

- 生成一个假的 `demo-debug.apk`
- 用来演示“构建 -> 找产物 -> 安装 -> 验收”的完整链路

### `tests/test_device_manager.py`
单元测试。

- 测 mock 设备是否可用
- 测预约和释放是否正常
- 测冒烟任务是否能生成摘要
- 测一键流水线是否能完整跑通

### `build_project_doc.py`
文档生成脚本。

- 生成桌面上的 Word 开发文档
- 内容是给面试讲解用的项目说明，不影响平台运行

## 真实设备接入说明

Android：

```bash
adb devices -l
```

HarmonyOS：

```bash
hdc list targets
```

iOS 模拟器：

```bash
xcrun simctl list devices booted -j
```

如果没有检测到真实设备，平台会展示 Android、iOS、HarmonyOS 三台演示设备，保证项目可以完整演示。

## 简历写法

移动端研发自测与多端云真机测试平台｜Python + FastAPI + ADB + HDC + simctl + pytest

- 针对团队测试机数量有限、设备占用不透明、安装包与冒烟验证重复耗时等问题，基于 FastAPI 搭建多端设备云测试平台，支持 Android、iOS、HarmonyOS 设备统一发现、预约占用、释放和使用记录追踪。
- 使用 Adapter 模式封装 ADB、HDC、xcrun simctl 等设备控制命令，实现远程截图、安装包上传安装、日志采集和设备能力展示，降低多端设备接入差异。
- 设计代码构建与一键验收流水线，支持配置本地仓库路径、构建命令和产物匹配规则，自动完成安装包构建、设备安装、冒烟测试、截图和日志采集。
- 设计移动端冒烟验收任务，覆盖设备在线检查、应用状态检查、启动应用、首页加载验证和日志采集，并输出执行步骤、报告文件和异常摘要。
- 平台支持无设备 mock 演示与真实设备自动接入，便于在测试机有限场景下提升设备利用率，减少研发自测和测试验收重复操作。

## 面试讲法

这个项目不是让测试机数量变多，而是提升有限测试机的使用效率，并把研发改完代码后的自测验收流程标准化。以前测试机状态不透明，谁在用、什么时候释放、安装包是否已装、冒烟结果如何都依赖口头沟通。平台把这些动作统一到 Web 页面，通过后端适配器调用 ADB/HDC/simctl，对不同系统设备做统一抽象，再把代码构建、安装、预约、截图、日志和冒烟任务沉淀成流水线记录。
