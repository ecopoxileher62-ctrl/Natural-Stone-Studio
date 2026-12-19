from pathlib import Path
from nss_app.services import planar
planar.engine_path()
from multi_outer_source import build_region_native_view
import hashlib,sys
source=Path(sys.argv[1]).read_bytes()
raw=planar.calculation_view(source)
r=planar.inspect(raw)[8]
print(hashlib.sha256(source).hexdigest(),r["outer_area_mm2"],r["hole_area_mm2"])
p=Path(sys.argv[2])
p.mkdir(exist_ok=True)
(p/'region9.dxf').write_bytes(build_region_native_view(raw,r['entity_handles']))
