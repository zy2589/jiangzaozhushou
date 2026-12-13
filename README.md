# 降噪助手 Mac 版

本分支保存清理后的 macOS 源码，支持本地音频、视频和链接下载降噪，也支持通过 DaVinci Resolve 脚本处理时间线音频。

## 文件说明

- `denoise_assistant.py` 为应用界面、下载和降噪处理。
- `launch_assistant.pyw` 为启动入口和单实例控制。
- `resolve_bridge.py` 为助手与 Resolve 之间的文件通信。
- `resolve_integration/降噪助手.lua` 为 Resolve 菜单脚本模板。
- `macos_resolve_agent.py` 为当前用户的 macOS 自动启动项安装和移除工具。
- `vendor_new/` 包含 TkinterDnD2 及 macOS 原生库。
- `licenses/` 和 `THIRD_PARTY_NOTICES.md` 保存第三方许可材料。

Windows 安装包、Windows 启动文件、旧构建目录和缓存已从这份源码中移除。共享 Python 源码中仍保留部分跨平台兼容代码。

## 源码运行

需要带 Tkinter 的 Python 3.13，以及可执行的 macOS 版 FFmpeg、FFprobe 和 DeepFilterNet。将这些程序配置到系统 PATH，或放在项目的 `tools/` 目录中。下载网页素材还需要 yt-dlp，部分站点解析需要 Deno。以上可执行程序不包含在本分支内。

在项目目录运行以下命令。

```bash
python3 launch_assistant.pyw
```

本分支未包含 Mac 应用打包脚本和已安装的独立应用包。

## Resolve 时间线降噪

首次启动助手时，会将脚本安装到当前用户的 Resolve Utility 目录。

```text
~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/降噪助手-修复版.lua
```

打开 Resolve 项目，在“工作区 → 脚本 → Utility”中运行“降噪助手-修复版”。助手收到连接后自动读取当前时间线和音轨。选择要处理的音轨、调整降噪强度，再点击“生成降噪并添加到 DaVinci”。结果放入所选音轨的下一条音轨，保留原音轨。

从 Resolve 自动打开尚未运行的助手，需要已安装的 Mac 应用以及当前用户的启动项。启动项工具要求应用位于 `~/Applications/降噪助手.app`，且包含 `Contents/MacOS/DenoiseAssistant` 启动入口。满足条件时，可运行以下命令。

```bash
python3 macos_resolve_agent.py install
```

运行 `python3 macos_resolve_agent.py remove` 可移除该启动项。仅运行源码、未安装启动项时，请先打开助手，再运行 Resolve 脚本。

## 本地素材和链接

拖入素材或点击“添加素材”后即可处理。视频保留原画面并替换音轨，音频输出 WAV，结果保存在素材所在目录。支持下载音视频直链和 yt-dlp 可解析的页面链接。登录限制、地区限制和站点变化可能使下载失败。

下载文件保存在 `~/Downloads/降噪助手下载`。设置和缓存位于 `~/Library/Application Support/DenoiseAssistant`。降噪结果中的人声保留程度受原始素材和降噪强度影响。

## 本次修复

- 修正 Mac Resolve 脚本的路径分隔符及受限 Lua 环境中的导入错误。
- 增加 Mac 启动请求监听和窗口恢复逻辑。
- 窗口高度适应内容，减少底部空白。
- 阻止 Mac 使用 Windows 降噪引擎。
- 改进网页下载进度和下载文件有效性检查。

此前已进行本地音视频、批量处理、HTTPS 直链及测试网页下载检查。各公开视频平台和长视频音画同步尚未全面验证。历史审核报告仅用于记录当时的检查结果。
