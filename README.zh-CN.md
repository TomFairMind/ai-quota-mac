# AI 余量 · Mac 桌面与菜单栏

[**下载 Apple 芯片版**](https://github.com/TomFairMind/ai-quota-mac/releases/download/v0.1.2/AI-Quota-macOS-arm64-preview.zip) · [首次打开被拦截](#首次打开被拦截) · [源码构建](README.md#build-from-source) · [English](README.md)

在 Mac 菜单栏或桌面查看 ChatGPT（Codex）、Claude Code、Gemini 应用和 Antigravity 的订阅余量与重置倒计时。

各服务提供哪些额度，就显示对应的每周或 5 小时余量。可以只选一家，也可以一键刷新四家的读数。应用可独立使用，也可与 [AwakeMesh 的额度规划工具](https://github.com/TomFairMind/quota-aware-dispatch/blob/main/README.zh-CN.md) 交换本地读数。

<img src="docs/preview-zh.png" width="412" alt="浅色和深色桌面卡片，图中读数均为示例">

## 安装到 Mac

**只想看余量？** 点上方下载链接即可独立安装，无需 AwakeMesh。想一起安装任务分配、独立复核和交接这三个技能，也可以从 [AwakeMesh 安装页](https://github.com/TomFairMind/quota-aware-dispatch/blob/main/README.zh-CN.md#ai-quota-for-mac) 选装小组件。已有应用会原样保留。

**仅支持 Apple 芯片 · macOS 13 或更高版本 · [v0.1.2 公开预览版](https://github.com/TomFairMind/ai-quota-mac/releases/tag/v0.1.2)**

解压下载的 ZIP，将 **AI Quota.app** 拖到「应用程序」，再从那里双击打开。应用自带运行环境。看到菜单栏的仪表图标后，就可以[查看示例](#查看示例)。

### 首次打开被拦截

此预览版只有本地临时签名，尚未经过 Apple 公证。如果系统提示无法验证开发者，或 Apple 无法检查应用是否含有恶意软件，请先确认下载来源可信、文件未经篡改，再按以下步骤操作。

1. 关闭提示，保留「应用程序」中的 **AI Quota**。
2. 点屏幕左上角的 **苹果菜单 → 系统设置 → 隐私与安全性**，向下滚动到「安全性」。
3. 找到 **AI Quota**，点「仍要打开」。按系统提示验证身份，再确认打开。

「仍要打开」通常只在尝试打开后约一小时内显示。超时可再次双击应用，然后回到设置。如果是单位管理的 Mac，且没有这个选项，请联系管理员。系统通常会记住对这份应用的选择。

**如果系统提示应用已损坏或将损坏电脑，请停止操作，不要强行打开。** 详见 Apple 的[安全打开应用说明](https://support.apple.com/zh-cn/102445)和[「仍要打开」按钮说明](https://support.apple.com/zh-cn/guide/mac-help/mh40617/mac)。

## 查看示例

1. 点桌面上的任意圆环或菜单栏仪表图标，选择 **齿轮 → 查看示例**。无需登录即可试用。
2. 选择「退出示例」，再从齿轮菜单的「一键刷新的数据源」中勾选服务。已检测到的 Codex 和 Antigravity 默认勾选。
3. 点桌面卡片或菜单中的 **↻** 读取最新余量。应用启动时不会自动查额。

拖动标题可以移动卡片，点图钉可以隐藏或恢复桌面卡片。外观和时区跟随系统。Mac 首选语言为中文时，应用显示简体中文，其他情况下显示英文。

**绿环表示周余量，蓝色水位表示 5 小时余量。** 倒计时箭头的颜色对应最先重置的额度。这些百分比来自服务商，不代表精确 token 数。缺失显示「—」，确认用尽才显示 0%。ChatGPT 只有周读数时不画水位。刷新失败保留上次读数和原始时间。橙点表示需要更新，过了重置时刻或满 3 小时就隐藏旧值。将鼠标悬停在圆环上可查看读数时间。

## 按需连接

| 服务 | 需要准备什么 |
| --- | --- |
| ChatGPT | 登录 Codex，可使用独立工具或兼容桌面应用自带的版本。显示 Codex 返回的账户额度，未覆盖 ChatGPT 所有模型的单独限制。 |
| Claude | 登录 Claude Code，勾选时选一个已获其信任的文件夹。只调用安全模式下的英文 `/usage` 页面，遇到登录或信任提示会停止。 |
| Gemini 应用 | 按下方说明选装 Chrome 扩展，也可以只导入协作读数。与 Antigravity 分栏显示。 |
| Antigravity | 登录 `agy`，读取 `agy usage --json` 返回的 Gemini Models 组。 |

程序会在常用安装目录、Homebrew、`~/.local/bin`、`~/.npm-global/bin` 及应用可见的 PATH 中查找工具。不需要向小组件提供密码或 API 密钥。服务商界面变更或登录失效时可能无法刷新，请先检查原工具。

### Gemini 应用的一次性设置

1. 在平时打开链接的 Chrome 用户资料中登录 [Gemini 官方用量页](https://gemini.google.com/usage)。当前适配 Pro 或 Ultra 页面，需能确认「刚刚更新」、额外用量关闭及两项额度和重置时间。中文按已见页面适配，英文只用模拟样例验证过。
2. 选择 **齿轮 → Gemini → 准备扩展**。应用会在本机登记接收程序，并在访达中选中扩展目录。打开 `chrome://extensions`，开启开发者模式，点击「加载已解压的扩展程序」。按 ⇧⌘G 输入 `~/Library/Application Support/AI Quota/GeminiUsage` 并选中它。
3. 点 **↻**。扩展只匹配 Gemini 用量页，在带本次刷新标记的标签中读取百分比和重置时间，连同时区及请求时间发回本机。普通标签、登录页面和已由你接手的页面会保留。移动应用后请重新设置并重新加载扩展。

部分 Chrome 版本关闭开发者模式后会停用本地扩展。浏览器不允许加载时可直接导入文件。取消勾选会停止主动刷新。彻底移除时，还需在 Chrome 删除扩展，并移除登记文件 `~/Library/Application Support/Google/Chrome/NativeMessagingHosts/org.aiquota.mac.gemini.json`。

## 可选的长期协作

在 **齿轮 → 导入余量 / 导出最新余量** 交换本地 JSON。已有脚本也可使用以下命令，按需选其中一条。

```sh
APP="$HOME/Applications/AI Quota.app/Contents/MacOS/AIQuota"
[ -x "$APP" ] || APP="/Applications/AI Quota.app/Contents/MacOS/AIQuota"
"$APP" --export > ai-quota.json
"$APP" --import < planner-readings.json
```

使用协作工具 `normalize.py` 生成的 `pools` 文件。导入保留原采集时间，拒绝过期、时间含糊和超过 15 分钟的文件内容，已有更新读数时不覆盖。导出只包含 15 分钟内且尚未重置的有效窗口。没有有效数据时返回空集合。待完成任务占比和是否仅消耗订阅额度均留空，由协作端另行确认。[字段映射](bridge.py) · [离线示例](test_bridge.py)

导入导出不会查账号。菜单打开时重新读取本机数据，卡片约每分钟重读一次。需要主动查额时用刷新按钮或 `"$APP" --refresh`。应用不自动派单、不安装协作工具，也不新增定时任务。

### 保留原始采样时间

每个服务在实际读到数据时记录自己的 `observed_at`，重试时沿用原值。采样时间未知就跳过，不能用写入时间代替。超过 15 分钟的读数不会导入。手动刷新还在等待时，如果同一服务已有更新读数，迟到的回执不会覆盖它。相同重置点下，较新的合法回升可以正常显示。

推荐使用上述带时区的 JSON。已有脚本也可用 `端名@采样秒=短窗,周窗`。采样时间用 Unix 秒，最多六位小数。缺窗写 `-`，其余用 `剩余百分数@月日时分秒`，重置时间按本机时区填写。下面示例的变量必须来自同一次 Codex 采样。

```sh
"$APP" "codex@${sample_seconds}=-,${weekly_left}@${weekly_reset}"
```

旧格式没有采样时间，只能在该服务没有读数时临时显示。应用会标注「采样时间未知」，导出时跳过它。无时间读数在刷新途中到达时，再刷新一次即可用新采样替换。

## 数据与构建

设置、选用的 Claude 文件夹路径和余量保存在 `~/Library/Application Support/AI Quota/`。应用不设遥测或云同步。手动刷新会通过所选服务自己的工具访问服务端。公开反馈请只用示例数据。示例和实际使用时显示同一组服务图标。详见[图标来源](BRANDS.md)和[代码的 MIT 许可](LICENSE)。

卸载时点电源按钮退出，移除应用，可按需清理上述数据目录。如曾启用 Gemini，另按上文移除扩展及登记文件。

开发者可在 Apple 芯片 Mac 上安装 [uv](https://docs.astral.sh/uv/)，在源码目录运行 `sh build.sh`，在 `build/` 取得压缩包。详见[构建与测试](README.md#build-from-source)和[第三方组件说明](notices/SOURCES.md)。已在一台 Apple 芯片 Mac 上做本地验证。Chrome 真实连接、Intel Mac 和其他 macOS 版本尚未验证。
