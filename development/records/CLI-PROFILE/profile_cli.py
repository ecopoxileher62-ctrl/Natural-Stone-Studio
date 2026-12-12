"""Bounded single-run diagnostic. Invoke from prepared candidate root."""
import cProfile
import faulthandler
import pstats
import signal
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[3]
output=Path(__file__).resolve().parent
sys.argv=['natural_stone_studio','generate',str(root/'development/records/CLI-RUN/boundary.dxf'),str(output/'candidate'), '--image',str(root/'references/originals/A/REF-A-original.webp'),'--seed','1022','--approve-reference']
class Deadline(Exception):
    pass

def stop(*_):
    raise Deadline('25 second diagnostic limit')

signal.signal(signal.SIGALRM,stop)
faulthandler.dump_traceback_later(5,repeat=True)
profile=cProfile.Profile()
signal.alarm(25)
try:
    from natural_stone_studio.__main__ import main
    profile.enable()
    print('CLI_EXIT',main())
except Deadline as exc:
    print(str(exc))
finally:
    signal.alarm(0)
    profile.disable()
    faulthandler.cancel_dump_traceback_later()
    profile.dump_stats(str(output/'profile.pstats'))
    with (output/'stats.txt').open('w') as stream:
        pstats.Stats(profile,stream=stream).strip_dirs().sort_stats('cumulative').print_stats(35)
