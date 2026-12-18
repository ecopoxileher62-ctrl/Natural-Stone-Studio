"""Compare every packaged curve case and timed 120 m² repeat to checked-in evidence."""
from collections import Counter
from pathlib import Path
import json
import ezdxf
from compare_perf01 import compare, read, root

if __name__ == "__main__":
    results = {"timed":compare("base",["deep3","deep4","deep5"]),
               "package":compare("base",["deep-package"]),
               "multi":compare("multi-base",["deep-multi"])}
    for name, types in (("arc",{"LINE":3,"ARC":1}), ("bulge",{"LWPOLYLINE":1}),
                        ("hole",{"LWPOLYLINE":1,"CIRCLE":1})):
        folder = root / ("deep-"+name)
        case = read(folder/"result.json")
        assert case["success"] and case["export"]["curved_boundary"]
        ref = Path(__file__).resolve().parents[1]/"tests/application/fixtures/curved"
        layout = read(next(folder.rglob("layout.json")))
        assert layout == read(ref/(name+"_layout.json")), name
        doc = ezdxf.readfile(folder/"plan.dxf")
        assert doc.units == 4
        outlines = Counter(e.dxftype() for e in doc.modelspace() if e.dxf.layer=="0A-景观主线")
        assert outlines == types
        assert len(doc.modelspace().query("TEXT")) == len(layout["faces"])
        results[name] = dict(outlines=outlines, export=case["export"])
    print(json.dumps(results,ensure_ascii=False,indent=2))
