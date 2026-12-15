"""Build the Apple Silicon app from pinned inputs on a macOS runner."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "降噪助手"
SOURCE_FILES = ["denoise_assistant.py", "resolve_bridge.py", "launch_assistant.pyw",
                "macos_resolve_agent.py"]
MANIFEST = ROOT / "ci/macos-dependencies.json"


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def download(spec: dict, destination: Path) -> None:
    if destination.is_file() and sha256(destination) == spec["sha256"]:
        return
    if urllib.parse.urlsplit(spec["url"]).scheme != "https":
        raise ValueError("Only HTTPS build inputs are accepted")
    partial = destination.with_suffix(".partial")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        request = urllib.request.Request(spec["url"], headers={"User-Agent": "DenoiseAssistant-build"})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as output:
            if urllib.parse.urlsplit(response.geturl()).scheme != "https":
                raise ValueError("Build download redirected away from HTTPS")
            received = 0
            while chunk := response.read(1024 * 1024):
                received += len(chunk)
                if received > spec["maximum_bytes"]:
                    raise ValueError("Build download exceeded size limit")
                output.write(chunk)
        if sha256(partial) != spec["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {destination.name}")
        partial.replace(destination)
    finally:
        partial.unlink(missing_ok=True)


def copy_source(source: str, destination: Path) -> None:
    src = ROOT / source
    if src.is_dir():
        shutil.copytree(src, destination, ignore=shutil.ignore_patterns(
            ".DS_Store", "__pycache__", "*.pyc", ".git",
        ))
    else:
        shutil.copy2(src, destination)


def build() -> Path:
    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise SystemExit("Build on an Apple Silicon macOS runner")
    pins = json.loads(MANIFEST.read_text())
    work = ROOT / "build/macos-arm64"
    dependencies = work / "dependencies"
    dependencies.mkdir(parents=True, exist_ok=True)
    for name in ["python", "deep-filter", "yt-dlp_macos", "deno"]:
        download(pins[name], dependencies / name)

    stage = work / "staging"
    if stage.exists():
        if stage.is_symlink():
            raise ValueError("Refusing symlink staging directory")
        shutil.rmtree(stage)
    resources = stage / f"{NAME}.app/Contents/Resources"
    macos = resources.parent / "MacOS"
    resources.mkdir(parents=True)
    macos.mkdir()
    # A verified archive is still extracted with path/link/device filtering and bounds.
    with tarfile.open(dependencies / "python", "r:gz") as archive:
        members = archive.getmembers()
        if len(members) > 20000 or sum(m.size for m in members) > 512 * 1024 * 1024:
            raise ValueError("Python archive exceeded extraction limits")
        archive.extractall(resources, members=members, filter="data")
    if not (resources / "python/bin/python3").is_file():
        raise ValueError("Missing bundled Python")

    for name in SOURCE_FILES:
        copy_source(name, resources / name)
    for name in ["resolve_integration", "licenses"]:
        copy_source(name, resources / name)
    copy_source("THIRD_PARTY_NOTICES.md", resources / "THIRD_PARTY_NOTICES.md")
    vendor = resources / "vendor_new"
    vendor.mkdir()
    copy_source("vendor_new/tkinterdnd2", vendor / "tkinterdnd2")
    copy_source("vendor_new/tkinterdnd2-0.6.4.dist-info", vendor / "tkinterdnd2-0.6.4.dist-info")
    native = vendor / "tkinterdnd2/tkdnd"
    for directory in native.iterdir():
        if directory.is_dir() and directory.name not in {"osx-arm64", "osx-arm64-tcl9"}:
            shutil.rmtree(directory)

    tools = resources / "tools"
    tools.mkdir()
    for name in ["deep-filter", "yt-dlp_macos"]:
        shutil.copy2(dependencies / name, tools / name)
    with zipfile.ZipFile(dependencies / "deno") as archive:
        member = archive.getinfo("deno")
        if member.is_dir() or member.file_size > 160 * 1024 * 1024:
            raise ValueError("Invalid Deno archive entry")
        with archive.open(member) as source, (tools / "deno").open("wb") as output:
            shutil.copyfileobj(source, output)
    for path in tools.iterdir():
        path.chmod(0o755)

    subprocess.run(["clang", "-arch", "arm64", "-mmacosx-version-min=14.0",
                    "-O2", "-Wall", "-Wextra", "-Werror",
                    str(ROOT / "ci/macos_launcher.c"), "-o", str(macos / "DenoiseAssistant")],
                   check=True)
    (resources.parent / "Info.plist").write_bytes(plistlib.dumps(dict(
        CFBundleName=NAME, CFBundleDisplayName=NAME,
        CFBundleExecutable="DenoiseAssistant",
        CFBundleIdentifier="com.zy2589.denoiseassistant",
        CFBundlePackageType="APPL", CFBundleVersion="20261215",
        CFBundleShortVersionString="2026.12.15",
        NSHighResolutionCapable=True, LSMinimumSystemVersion="14.0",
    )))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    provenance = {
        "source_commit": commit,
        "target": pins["target"],
        "minimum_macos": "14.0",
        "dependencies": pins,
        "included_sources": {name: sha256(resources / name) for name in SOURCE_FILES},
        "bundled_ffmpeg": False,
        "signing": "ad-hoc only; no Developer ID certificate or notarization",
    }
    (resources / "BUILD-MANIFEST.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    app = resources.parent.parent
    subprocess.run(["codesign", "--force", "--sign", "-", str(app)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    output = dist / f"DenoiseAssistant-macOS-arm64-{commit[:8]}.zip"
    subprocess.run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent",
                    str(app), str(output)], check=True)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("Distribution ZIP integrity check failed")
    output.with_suffix(".zip.sha256").write_text(
        f"{sha256(output)}  {output.name}\n", encoding="utf-8")
    shutil.copy2(resources / "BUILD-MANIFEST.json", dist / "BUILD-MANIFEST.json")
    return app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["aarch64-apple-darwin"], default="aarch64-apple-darwin")
    parser.parse_args()
    print(build(), flush=True)


if __name__ == "__main__":
    main()
