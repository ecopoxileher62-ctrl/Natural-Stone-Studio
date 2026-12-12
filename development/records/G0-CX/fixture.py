"""Archive historical unit-test geometry only. No visual evaluation."""
from dataclasses import asdict
from hashlib import sha256
import json

import shapely
from shapely.geometry import box
from natural_stone_studio.core.style_preset import load_builtin_style
from natural_stone_studio.core.topology import validate_closed_regions
from natural_stone_studio.visual_baseline import generator

for style in ("STYLE_DENSE", "STYLE_LARGE"):
    boundary = box(0, 0, 4000, 3000)
    image = load_builtin_style(style).image
    seed, stones, topology, flags = generator.generate(boundary, style, reference_image=image)
    print(json.dumps(dict(style=style, seed=seed, shapely=shapely.__version__,
                          geos=shapely.geos_version_string, image_sha256=sha256(image).hexdigest(),
                          digest=sha256(b"".join(g.wkb for _, g in sorted(stones.items()))).hexdigest(),
                          errors=validate_closed_regions(boundary, stones, topology),
                          flags=flags, stones=stones, topology=asdict(topology)),
                     default=lambda g: g.wkb_hex, sort_keys=True))
