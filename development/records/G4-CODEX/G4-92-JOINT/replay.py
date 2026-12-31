from pathlib import Path
import sys,json,time,cProfile,pstats
from stone_limit_worker import LIVE
sys.path.insert(0,str(LIVE))
import curve_trial,regions,planar_speed
from board_clearance import redistribute
from grade_bands import large_band_upper_mm
root=Path(__file__).resolve().parent
scale=json.loads((root/"sample/scale-plan.json").read_bytes())
planar_speed.install()
net=(1200,900)
planar_speed.set_largest_board("E",scale["reference_long_mm"],large_band_upper_mm(*net))
d=json.loads((root/"sample/geometry.json").read_bytes())
limits=json.loads((root/"sample/limits.json").read_bytes())
import signal
prof=cProfile.Profile()
start=time.perf_counter()
import board_clearance
from shapely.geometry import LineString
def trace(frame,event,arg):
    if event=="call" and time.perf_counter()-start>12:raise TimeoutError
import threading
def interrupt():
    import _thread
    _thread.interrupt_main()
timeout=threading.Timer(15,interrupt)
timeout.start()
try:
 prof.enable()
 print(redistribute(d["edges"],net,limits,scale["unit_mm"])[1])
except KeyboardInterrupt:
 print("bounded replay")
finally:
 prof.disable()
 timeout.cancel()
 pstats.Stats(prof).strip_dirs().sort_stats("cumtime").print_stats(20)
