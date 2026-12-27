"""Inject a rejection after pool startup. The child simulates a hung scoring job."""
import concurrent.futures
import os,time,json,shutil,multiprocessing
from pathlib import Path
from unittest.mock import patch

class StuckPool(concurrent.futures.ProcessPoolExecutor):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.stalled=self.submit(time.sleep,90)
        self.submit(os.getpid).result(timeout=15)

def reject(*args,**kwargs):
    raise ValueError("Injected rejection after pool startup")

if __name__=='__main__':
    import planar_worker,stone_limit_worker
    root=Path(__file__).resolve().parent
    dest=root/'injected'
    dest.mkdir(exist_ok=True)
    for f in ['request.json','source.dxf']:
        shutil.copyfile(root/'fixed/C1800/1'/f,dest/f)
    os.environ['NSS_FIXED_SEED_TEST']='1'
    start=time.monotonic()
    with patch.object(concurrent.futures,'ProcessPoolExecutor',StuckPool),patch.object(
            stone_limit_worker,'_generate_with_limits',reject):
        try:
            planar_worker.generate(dest)
        except ValueError as error:
            assert str(error)=='Geometry failed'
        else:
            raise AssertionError('unexpected success')
    elapsed=time.monotonic()-start
    attempts=json.loads((dest/'seed-attempts.json').read_bytes())
    print(attempts[0]['detail'],elapsed,'children',multiprocessing.active_children())
    assert attempts[0]['detail'].startswith('Injected rejection')
    assert not multiprocessing.active_children() and not (dest/'layout.json').exists()
    assert elapsed<30
