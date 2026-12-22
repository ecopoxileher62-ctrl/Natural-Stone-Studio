"""Audit repeatability, including ordered native curves, topology and DXF entities."""
from pathlib import Path
from hashlib import sha256
import json
from statistics import median
import sys
import ezdxf

root = Path(sys.argv[1])
read = lambda path: json.loads(path.read_bytes())


def signature(path):
    doc = ezdxf.readfile(path)
    assert doc.units == 4
    layers = ("0A-景观主线","OF-填充","0F-铺装编号")
    assert [doc.layers.get(l).color for l in layers] == [4,251,7]
    rows = []
    for e in doc.modelspace():
        if e.dxftype() == "TEXT":
            payload = [e.dxf.text,tuple(e.dxf.insert),tuple(e.dxf.align_point),e.dxf.height]
        else:
            assert e.dxftype() == "LWPOLYLINE"
            payload = [e.closed, list(e.get_points())]
        rows.append([e.dxftype(), e.dxf.layer, e.dxf.color, payload])
    return rows


def compare(reference, tests):
    expected = root/reference
    times = []
    values = {}
    for name in [reference,*tests]:
        run = root/name
        record = read(run/"result.json")
        assert record["success"]
        assert record["input_sha256"] == read(expected/"result.json")["input_sha256"]
        assert signature(run/"plan.dxf") == signature(expected/"plan.dxf"), name
        layouts = sorted(run.rglob("layout.json"))
        original = sorted(expected.rglob("layout.json"))
        assert len(layouts) == len(original) > 0
        hashes = []
        for a,b in zip(layouts,original):
            assert a.read_bytes() == b.read_bytes(), (name,"layout")
            hashes.append(sha256(a.read_bytes()).hexdigest())
            for file,ignored in [("geometry.json",["input_sha256"]),("report.json",["seconds"]),
                                 ("size-generation-trace.json",["processes","score_cpu","candidate_penalty_cache"])]:
                x,y = [read(p.parent/"actual"/file) for p in (a,b)]
                for key in ignored:
                    x.pop(key,None)
                    y.pop(key,None)
                assert x == y,(name,file,[k for k in set(x)|set(y) if x.get(k)!=y.get(k)])
        values[name] = dict(seconds=record["click_to_render"], export=record["export_seconds"],
                            layout_sha256=hashes)
        if name != reference:
            times.append(record["click_to_render"])
    return dict(runs=values, fastest=min(times), median=median(times), slowest=max(times),
                speedup=values[reference]["seconds"]/median(times))


if __name__ == "__main__":
    print(json.dumps({"multi":compare("multi-base",["multi-fast"]),
                      "package":compare("base",["package"]),
                      "single":compare("base",["r1","r2","r3"])},indent=2))
