from pathlib import Path
from nss_app.services import planar
import json
root=Path(__file__).resolve().parent
layout=json.loads((root.parent/"G4-66-FIELD/field/C-1-1800-standard/1/layout.json").read_bytes())
layout["locked_stones"]=[f["number"] for f in layout["faces"]]
before=json.dumps(layout)
for mode in ("regenerate","free","split","merge"):
    try:
        planar.edit_stone(layout,"R1-M04",mode,1,layout["faces"][3]["center"])
    except ValueError as exc:
        print(mode,exc)
    else:
        raise AssertionError(mode)
    assert json.dumps(layout)==before
