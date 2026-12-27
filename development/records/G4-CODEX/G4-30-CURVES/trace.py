from pathlib import Path
import sys, json
import planar_worker,partition_guard,reference_partition
old=partition_guard.guard_partition
def guard(edges,*args):
 for i,e in enumerate(edges):
  print(i,e['owners'],e['nodes'],[(round(x),round(y)) for x,y in [e['points'][0],e['points'][-1]]],flush=True)
 return old(edges,*args)
partition_guard.guard_partition=guard
planar_worker.SEED_RECOVERY=()
planar_worker.generate(Path(sys.argv[1]))
