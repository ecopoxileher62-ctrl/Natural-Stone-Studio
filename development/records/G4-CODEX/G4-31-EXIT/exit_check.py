from concurrent.futures import ProcessPoolExecutor
import time, multiprocessing, os
from score_cleanup import close_scores

if __name__ == '__main__':
    for stalled in (False,True):
        pool=ProcessPoolExecutor(2)
        pool.submit(os.getpid).result()
        if stalled:
            pending=pool.submit(time.sleep,60)
            time.sleep(.5)
        start=time.monotonic()
        try:
            raise ValueError("geometry rejected")
        except ValueError:
            stopped=close_scores(pool,timeout=1)
        elapsed=time.monotonic()-start
        print(stalled,elapsed,stopped,multiprocessing.active_children())
        assert bool(stopped)==stalled and elapsed<6 and not multiprocessing.active_children()
