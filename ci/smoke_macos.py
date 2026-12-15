"""Run packaging checks only on the disposable GitHub macOS runner."""
from pathlib import Path
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "build/macos-arm64/staging/降噪助手.app"
RES = APP / "Contents/Resources"

payload = r'''
import subprocess,tempfile,wave
from pathlib import Path
import denoise_assistant as d
from tkinterdnd2 import TkinterDnD
root=TkinterDnD.Tk()
root.withdraw()
root.update_idletasks()
root.destroy()
settings=d.default_settings()
assert d.deep_filter_path(settings).startswith(str(Path.cwd()/"tools"))
with tempfile.TemporaryDirectory(prefix="denoise-ci-") as temp:
    source=Path(temp)/"fixture.wav"
    output=Path(temp)/"processed.wav"
    subprocess.run([d.ffmpeg_path(settings),"-v","error","-f","lavfi","-i",
        "anoisesrc=d=1:r=48000:a=0.02","-ac","2","-c:a","pcm_s16le",str(source)],check=True)
    d.process_audio_file(source,output,settings)
    with wave.open(str(output),"rb") as f:
        assert f.getframerate()==48000 and f.getnchannels()==2
        assert abs(f.getnframes()/48000-1)<0.01
print("PASS: bundled Python/Tk/TkinterDnD2, dependency paths and 1-second local denoising")
'''
subprocess.run([str(RES / "python/bin/python3"), "-EsB", "-c", payload],
               cwd=RES, check=True, timeout=120)
subprocess.run([str(RES / "tools/yt-dlp_macos"), "--ignore-config", "--version"],
               check=True, timeout=30)
subprocess.run([str(RES / "tools/deno"), "--version"], check=True, timeout=30)
with tempfile.TemporaryFile() as log:
    process = subprocess.Popen([str(APP / "Contents/MacOS/DenoiseAssistant")],
                               stdout=log, stderr=log)
    try:
        time.sleep(8)
        if process.poll() is not None:
            log.seek(0)
            raise RuntimeError("Packaged launcher exited early\n" +
                               log.read().decode("utf-8", errors="replace")[-4000:])
        print("PASS: packaged launcher remained running during the 8-second startup check")
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
