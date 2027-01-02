from pathlib import Path
import json,sys
from stone_limit_worker import run
from concurrent.futures import ThreadPoolExecutor
import subprocess
root=Path(__file__).parent
if __name__=='__main__':
 if len(sys.argv)==1:
    def job(i):
        with (root/f'capacity{i}.log').open('w') as f:
            subprocess.run([sys.executable,__file__,str(i)],stdout=f,stderr=f,check=True)
    with ThreadPoolExecutor(3) as pool:list(pool.map(job,[3,6,25]))
 else:
    i=sys.argv[1]
    d=root/'full'/i
    out=root/'capacity'/i
    out.mkdir(parents=True,exist_ok=True)
    scale=json.loads((d/'scale-plan.json').read_bytes())
    count=scale['stock_based_count']
    if i=='25':
        count=scale['piece_count']-3
    scale.update(piece_count=count,whole_board_targets=True,balance_nodes=True)
    print(run(d/'source.dxf','A',43,count,(1800.,1200.),out,d/'limits.json',desktop=True,reference_layout=True,scale_plan=scale,budget=900))
