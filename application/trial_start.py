"""Windows trial bootstrap. Keep diagnostics outside the portable installation."""
import os
from pathlib import Path
import runpy
import sys
import tempfile
import traceback
from datetime import datetime


def launch():
    for folder in (os.getenv("LOCALAPPDATA"), tempfile.gettempdir()):
        if not folder:
            continue
        try:
            log = Path(folder)/"Natural Stone Studio"/"startup.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            stream = log.open("a", encoding="utf-8", errors="replace", buffering=1)
            break
        except OSError:
            continue
    else:
        stream = sys.stderr
    if stream:
        print(datetime.now().isoformat(), sys.executable, file=stream)
        if sys.stderr is None:
            sys.stderr = stream
        if sys.stdout is None:
            sys.stdout = stream
    try:
        # Ignore inherited plugin paths from unrelated CAD or Qt installations.
        for key in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH"):
            os.environ.pop(key, None)
        if "--workbench-check" not in sys.argv:
            os.environ["QT_QPA_PLATFORM"] = "windows"
        runpy.run_module("nss_app", run_name="__main__", alter_sys=True)
    except Exception:
        if stream:
            traceback.print_exc(file=stream)
        if sys.stderr is not stream:
            traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(launch())
