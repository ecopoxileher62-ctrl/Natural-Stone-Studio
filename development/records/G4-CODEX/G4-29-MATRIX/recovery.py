from matrix import run, ThreadPoolExecutor,root
from extended import cases
import json
def failed(name):
    return 'failure' in json.loads((root/name/'result.json').read_bytes())
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(run,[('desktop-'+c[0],*c[1:]) for c in cases[::-1] if failed(c[0])]))
