"""Stage timings for an isolated Windows benchmark copy only."""
import ctypes
import json
from pathlib import Path
import sys
import time

folder = Path(sys.argv[1])
start = time.perf_counter()


def sample():
    counters = (ctypes.c_size_t * 10)()
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), ctypes.sizeof(counters)):
        raise ctypes.WinError()
    return time.perf_counter(), time.process_time(), counters[2], counters[1]


def watch(module, names):
    def wrap(func):
        def call(*args, **kw):
            t, cpu, rss, _ = sample()
            try:
                return func(*args, **kw)
            finally:
                end, used, current, peak = sample()
                with (folder / "timing.jsonl").open("a") as stream:
                    print(json.dumps(dict(name=func.__name__, start=t-start, wall=end-t,
                                          cpu=used-cpu, rss=current, peak_process=peak)), file=stream)
        return call
    for name in names.split():
        setattr(module, name, wrap(getattr(module, name)))


import planar_worker
from stone_limit_worker import LIVE
sys.path.insert(0, str(LIVE))
import curve_trial
import shared_seam_runtime
if (Path(__file__).parent / "planar_speed.py").exists():
    import planar_speed
    watch(planar_speed, "optimize allocate")
watch(curve_trial, "partition optimize bind project separate allocate joint_selection check write_read readback preview")
watch(shared_seam_runtime, "coordinate")
watch(planar_worker, "run generate")
if __name__ == "__main__":
    planar_worker.generate(folder)
