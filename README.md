# 降噪助手 Mac 版

本分支保存清理后的 macOS 源码，支持本地音频、视频和链接下载降噪，也支持通过 DaVinci Resolve 脚本处理时间线音频。

当前维护分支为 [macos-cleanup-20261214](https://github.com/zy2589/jiangzaozhushou/tree/macos-cleanup-20261214)。源码在 GitHub Actions 中构建为 Apple 芯片版 Mac 应用。此前仓库中的 Windows 发布包和历史说明不代表本分支的 Mac 发行状态。

本地素材的降噪由本机 DeepFilterNet 完成。链接下载需要联网，网页解析还可能获取 yt-dlp 的外部 JavaScript 组件。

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

## 仓库自动构建与下载

从 [macOS 2026-12-15 Release](https://github.com/zy2589/jiangzaozhushou/releases/tag/macOS-v2026.12.15) 下载 `DenoiseAssistant-macOS-arm64-f0be0350.zip`。同一页面提供 SHA-256 校验文件、`BUILD-MANIFEST.json` 和完整安全审核报告。

后续开发构建可打开 [Build macOS Apple Silicon](https://github.com/zy2589/jiangzaozhushou/actions/workflows/build-macos.yml)，选择成功的构建，在 Artifacts 中下载 `DenoiseAssistant-macOS-arm64`。下载 Actions 构建产物需要登录 GitHub，产物保留 30 天。

解压应用 ZIP，将“降噪助手.app”放到 `~/Applications`。这个版本适用于 macOS 14 及以上的 Apple 芯片 Mac，Intel 构建尚未提供。最低系统版本同时考虑了随包 Tcl 9 拖放库的要求。应用使用临时签名，尚无 Developer ID 签名和 Apple 公证。

应用自带 Python、Tk、DeepFilterNet、yt-dlp 和 Deno。FFmpeg 与 FFprobe 不随包分发，需要另行安装并让助手能够找到。Homebrew 用户可运行以下命令。

```bash
brew install ffmpeg
```

运行本分支的构建脚本也需要 Apple 芯片 Mac、Python 3.13 和 Xcode 命令行工具。构建不会使用本机应用目录或用户素材。

```bash
python3 build_macos.py --target aarch64-apple-darwin
```

依赖版本及摘要固定在 `ci/macos-dependencies.json`。Actions 执行归档完整性、签名结构、Tk/拖放库、启动进程和一秒测试音频降噪检查。构建成功不代表已完成完整界面、Resolve 时间线或安全验收。

## Resolve 时间线降噪

首次启动助手时，会将脚本安装到当前用户的 Resolve Utility 目录。

```text
~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/降噪助手-修复版.lua
```

打开 Resolve 项目，在“工作区 → 脚本 → Utility”中运行“降噪助手-修复版”。助手收到连接后自动读取当前时间线和音轨。选择要处理的音轨、调整降噪强度，再点击“生成降噪并添加到 DaVinci”。结果放入所选音轨的下一条音轨，保留原音轨。

“只处理时间线 In/Out 标记范围”可缩小处理区间。成功写回时间线后，助手会按完成流程退出，Resolve 保持打开。脚本更新后请重新运行菜单脚本；菜单没有刷新时再重启 Resolve。

从 Resolve 自动打开尚未运行的助手，需要已安装的 Mac 应用以及当前用户的启动项。启动项工具要求应用位于 `~/Applications/降噪助手.app`，且包含 `Contents/MacOS/DenoiseAssistant` 启动入口。满足条件时，可运行以下命令。

```bash
python3 macos_resolve_agent.py install
```

运行 `python3 macos_resolve_agent.py remove` 可移除该启动项。仅运行源码、未安装启动项时，请先打开助手，再运行 Resolve 脚本。

该启动项位于当前用户的 `~/Library/LaunchAgents/local.lucas.DenoiseAssistant.resolve.plist`，监视本地启动请求。安装后会跨登录保留。修改应用位置后，需要同步调整启动项。

## 本地素材和链接

拖入素材或点击“添加素材”后即可处理。视频保留原画面并替换音轨，音频输出 WAV，结果保存在素材所在目录。支持下载音视频直链和 yt-dlp 可解析的页面链接。登录限制、地区限制和站点变化可能使下载失败。

下载文件保存在 `~/Downloads/降噪助手下载`。设置和缓存位于 `~/Library/Application Support/DenoiseAssistant`。降噪结果中的人声保留程度受原始素材和降噪强度影响。

Resolve 工作缓存位于 `Cache/DaVinciResolve`，超过 7 天的工作文件会自动清理。保留音频位于 `Cache/Retained`，不参与该自动清理。删除保留音频可能让已有 Resolve 项目出现媒体离线。

结果文件使用“_降噪”后缀；同名文件已存在时会追加编号。视频主要采用原画面流复制，源容器不支持合成结果时会尝试输出 MKV。请在重要项目中复核成品时长、音画同步和声音质量。

## 本次修复

- 修正 Mac Resolve 脚本的路径分隔符及受限 Lua 环境中的导入错误。
- 增加 Mac 启动请求监听和窗口恢复逻辑。
- 窗口高度适应内容，减少底部空白。
- 阻止 Mac 使用 Windows 降噪引擎。
- 改进网页下载进度和下载文件有效性检查。

此前已进行本地音视频、批量处理、HTTPS 直链及测试网页下载检查。各公开视频平台和长视频音画同步尚未全面验证。历史审核报告仅用于记录当时的检查结果。

## 安全审核状态

2026 年 12 月 15 日已完成本轮限定范围的审核，覆盖输入注入、文件边界、下载和网络、Resolve 通信、启动权限、依赖及制品。完整记录见 [Mac 版安全审核报告](docs/security/降噪助手安全审核报告-20261215.md) 和 [PNG 全文长图](docs/security/exports/降噪助手安全审核报告-20261215-完整版.png)。报告记录 9 项发现和 13 项隔离检查，本轮没有修复其中的应用风险，不构成全软件安全验收通过。

现有 [SECURITY_AUDIT.md](SECURITY_AUDIT.md) 和 `SECURITY_AUDIT.png` 为历史材料，其中的 Windows 启动器、构建校验及依赖描述不能作为当前 Mac 安装版已通过审核的证据。
