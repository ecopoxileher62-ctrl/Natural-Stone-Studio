import json,sys,traceback
from pathlib import Path
from board_edit import edit
root=Path(__file__).resolve().parent
d=json.loads((root.parent/'G4-66-FIELD/field/C-1-1800-standard/1/layout.json').read_bytes())
for mode in ('size','bend','shape'):
    for face in d['faces'][:8]:
        try:
            v=edit(d,face['number'],mode,2. if mode=="shape" else 5.,face['center'])
            print(mode,face['number'],v['manual_edits'][-1])
            (root/f'{mode}.json').write_text(json.dumps(v))
            break
        except ValueError as e:
            print(mode,face['number'],str(e)[:90])
