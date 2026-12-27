from matrix import run,cases,ThreadPoolExecutor,root
import os
os.environ['NSS_FIXED_SEED_TEST']='1'
with ThreadPoolExecutor(3) as pool:
    list(pool.map(run, [('fit-'+c[0],*c[1:]) for c in cases if c[0] in ('large','more_small','more_large')]))
