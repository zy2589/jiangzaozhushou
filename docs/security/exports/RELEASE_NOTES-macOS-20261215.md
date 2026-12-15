降噪助手 macOS Apple 芯片版，版本 2026.12.15。

### 下载与运行

- 下载 `DenoiseAssistant-macOS-arm64-f0be0350.zip`，解压后将“降噪助手.app”移到 `~/Applications`。
- 支持 macOS 14 及以上的 Apple 芯片 Mac；本次没有 Intel 安装包。
- 随包包含 Python、Tk、DeepFilterNet、yt-dlp 和 Deno。
- FFmpeg / FFprobe 需要自行安装并加入 PATH；Homebrew 用户可以执行 `brew install ffmpeg`。
- 应用使用临时签名，尚未使用 Developer ID 签名或 Apple 公证。

### 来源与校验

- 构建源码：`f0be03500d7f375c1c6fa7b74fb0170811f7a073`，分支 `macos-cleanup-20261214`。
- GitHub Actions 构建：[49443393661](https://github.com/zy2589/jiangzaozhushou/actions/runs/49443393661)。
- 同时提供应用 ZIP 的 `.sha256` 校验文件和 `BUILD-MANIFEST.json`，记录依赖与源码摘要。
- 构建使用固定依赖输入，校验 SHA-256，并进行打包、运行时和本地一秒合成噪声降噪检查。

### 安全审核

附件提供完整 Markdown 报告与高清 PNG 长图。审核记录了 9 项发现，本次构建没有修复报告中的应用风险，不能视为全软件安全验收通过。旧安装版中不可再分发的 FFmpeg 二进制未包含在本次安装包中。详细证据、攻击前提、检查结果及未覆盖范围见附件报告。

Windows 版本仍可从历史 Releases 下载。
