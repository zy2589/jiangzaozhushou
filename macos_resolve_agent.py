"""Install or remove the current user's on-demand Resolve launch agent."""
import os
import plistlib
import subprocess
import sys
from pathlib import Path


def main():
    label = "local.lucas.DenoiseAssistant.resolve"
    domain = f"gui/{os.getuid()}"
    target = Path.home() / "Library/LaunchAgents" / (label + ".plist")
    app = Path.home() / "Applications/降噪助手.app"
    request = Path.home() / "Library/Application Support/DenoiseAssistant/ResolveBridge/launch.request"
    if sys.argv[1:] not in (["install"], ["remove"]):
        raise SystemExit("usage: macos_resolve_agent.py install|remove")
    if target.exists():
        subprocess.run(["launchctl", "bootout", domain + "/" + label], check=False)
    if sys.argv[1] == "remove":
        target.unlink(missing_ok=True)
        return
    if not (app / "Contents/MacOS/DenoiseAssistant").is_file():
        raise SystemExit("找不到降噪助手应用")
    target.parent.mkdir(parents=True, exist_ok=True)
    request.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(plistlib.dumps(dict(
        Label=label, ProgramArguments=["/usr/bin/open", str(app)],
        WatchPaths=[str(request)], ThrottleInterval=1, LimitLoadToSessionType="Aqua",
    )))
    subprocess.run(["launchctl", "bootstrap", domain, str(target)], check=True)


if __name__ == "__main__":
    main()
