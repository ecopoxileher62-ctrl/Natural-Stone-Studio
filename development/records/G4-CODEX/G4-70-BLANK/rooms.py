from generate import *
from shapely.affinity import translate
src=sample("R1-Mw04")
d,p,_=domains(src)
for seed in (44,45):
    folder=root/f"room-{seed}"
    prepare(src,d,folder,seed)
    subprocess.run([sys.executable,str(Path("research/g2_chatgpt/planar_worker.py")),str(folder)],check=True)
