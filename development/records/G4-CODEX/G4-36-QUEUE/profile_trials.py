from pathlib import Path
import cProfile,pstats
root=Path(__file__).resolve().parent
s=(root/'check.py').read_text(encoding='utf-8-sig').split('    # Replace')[0]
s=s.replace('n=0','prof=cProfile.Profile()\nn=0').replace('trial(*args,states,empty)','prof.runcall(trial,*args,states,empty)')
exec(s+'    n+=1\n    if n==16: break\n')
pstats.Stats(prof).strip_dirs().sort_stats('cumulative').print_stats(35)
