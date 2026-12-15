"""Negative tests for build downloads. No actual downloads or app installation."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("audit_build", ROOT / "build_macos.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
results = []

class Response(io.BytesIO):
    def __init__(self, data, url="https://audit.invalid/file"):
        super().__init__(data)
        self.url = url
    def geturl(self):
        return self.url

with tempfile.TemporaryDirectory(prefix="denoise-build-audit-") as temp:
    folder = Path(temp)
    good = {"url": "https://audit.invalid/file",
            "sha256": hashlib.sha256(b"safe").hexdigest(), "maximum_bytes": 4}
    cases = [
        ("hash mismatch", {**good, "sha256": "0" * 64}, Response(b"safe")),
        ("size limit", good, Response(b"oversize")),
        ("HTTP redirect", good, Response(b"safe", "http://audit.invalid/file")),
        ("HTTP initial URL", {**good, "url": "http://audit.invalid/file"}, Response(b"safe")),
    ]
    for index, (name, definition, response) in enumerate(cases):
        target = folder / str(index)
        with patch("urllib.request.urlopen", return_value=response):
            try:
                build.download(definition, target)
            except ValueError:
                assert not target.exists() and not target.with_suffix(".partial").exists()
                results.append({"check": name, "result": "PASS"})
            else:
                raise AssertionError(name)
    target = folder / "valid"
    with patch("urllib.request.urlopen", return_value=Response(b"safe")):
        build.download(good, target)
    assert target.read_bytes() == b"safe"
    with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network")):
        build.download(good, target)
    results.append({"check": "valid hash and verified cache reuse", "result": "PASS"})

print(json.dumps(results, indent=2))
