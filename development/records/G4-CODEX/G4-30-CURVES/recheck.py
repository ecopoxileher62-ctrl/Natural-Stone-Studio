from pathlib import Path
import sys,os
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'G4-29-MATRIX'))
import matrix,extended
matrix.root=root/'recheck44'
matrix.root.mkdir(exist_ok=True)
os.environ['NSS_FIXED_SEED_TEST']='1'
generate=matrix.planar.generate
def recheck(raw,configs,folder,seed,progress):
    return generate(raw,configs,folder,44,progress)
matrix.planar.generate=recheck
matrix.run(next(case for case in extended.cases if case[0]=='C1800'))
file=matrix.root/'C1800/result.json'
result=matrix.json.loads(file.read_bytes())
result['seed']=44
file.write_text(matrix.json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
