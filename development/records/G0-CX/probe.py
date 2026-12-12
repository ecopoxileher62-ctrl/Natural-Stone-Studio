"""Run from a verified, isolated candidate root using python -m or PYTHONPATH=."""
import hashlib
import json
from pathlib import Path

from natural_stone_studio.core.global_graph_generator import GlobalGraphConfig
from natural_stone_studio.core.reference_learning import analyze_reference_image
from natural_stone_studio.core.style_preset import (
    PavingStylePreset, builtin_style_id_for_image, load_builtin_style, resolve_generation_preset,
)

repo = Path(__file__).resolve().parents[3]
images = json.loads((repo / "references/originals/MANIFEST.json").read_text())["images"]
for name in ("STYLE_DENSE", "STYLE_LARGE"):
    preset = load_builtin_style(name)
    print(name, hashlib.sha256(preset.image).hexdigest(),
          {k: len(preset.profile.get(k, [])) for k in (
              "feature_distributions", "edge_orientation_histogram_12", "neighbor_degree_histogram")})

for entry in images:
    path = repo / entry["repository_path"]
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != entry["sha256"]:
        raise ValueError(path.name)
    style = entry["style_id"]
    route = builtin_style_id_for_image(data)
    print(style, digest, "builtin", route)
    if style not in ("A", "B"):
        continue
    profile = analyze_reference_image(path, style_id=style, source_image=data).profile
    print(json.dumps(profile, sort_keys=True, ensure_ascii=False))
    assert profile["source_sha256"] == digest
    preset = PavingStylePreset(style, path.name, data, profile, GlobalGraphConfig())
    try:
        resolve_generation_preset(preset)
    except ValueError as exc:
        print(style, str(exc))
        if "人工审批" not in str(exc):
            raise
    else:
        raise AssertionError("Unexpected automatic approval")
