"""Diagnostic two-face seam replacement experiment. Coordinates are in mm."""

import json
from dataclasses import dataclass
from math import isfinite

from shapely.geometry import LineString, Point as GeometryPoint, Polygon
from shapely.ops import unary_union

Point = tuple[float, float]
Path = tuple[Point, ...]


@dataclass(frozen=True)
class SeamTrial:
    region: Polygon
    seam: Path
    # Each return path follows the immutable boundary back to the seam start.
    forward_return: Path
    reverse_return: Path

    def evaluate(self, proposal: Path, area_tolerance: float) -> dict:
        """Evaluate a proposal without mutating either face or the source boundary."""
        if not isfinite(area_tolerance) or area_tolerance < 0:
            raise ValueError("Expected a finite nonnegative area tolerance")
        if any(not isfinite(value) for point in proposal for value in point):
            raise ValueError("Non-finite seam coordinates")
        # Polygon would silently add closing segments to disconnected returns.
        for side, boundary, start, end in (
            ("forward", self.forward_return, self.seam[-1], self.seam[0]),
            ("reverse", self.reverse_return, self.seam[0], self.seam[-1]),
        ):
            if (len(boundary) < 2 or boundary[0] != start or boundary[-1] != end
                    or not self.region.boundary.covers(LineString(boundary))):
                return {"failure": "invalid_return", "side": side, "coordinates_mm": boundary}
        if len(proposal) < 2 or proposal[0] != self.seam[0] or proposal[-1] != self.seam[-1]:
            return {"failure": "endpoint_mismatch", "coordinates_mm": proposal}
        curve = LineString(proposal)
        coordinates = tuple(curve.coords)
        if not curve.is_simple or len(set(coordinates)) != len(coordinates):
            return {"failure": "invalid_seam", "coordinates_mm": proposal}
        if not self.region.covers(curve) or not curve.relate_pattern(
            self.region.boundary, "F********"
        ):
            return {"failure": "seam_hits_boundary", "coordinates_mm": proposal}

        chord = LineString((proposal[0], proposal[-1]))
        sagitta = max(chord.distance(GeometryPoint(p)) for p in proposal)
        if sagitta == 0:
            return {"failure": "straight_internal_seam", "coordinates_mm": proposal}

        faces = [
            Polygon(proposal + self.forward_return[1:]),
            Polygon(proposal[::-1] + self.reverse_return[1:]),
        ]
        if any(not face.is_valid or face.area <= 0 for face in faces):
            return {"failure": "invalid_face", "coordinates_mm": proposal}

        union = unary_union(faces)
        metrics = {
            "outside_mm2": union.difference(self.region).area,
            "uncovered_mm2": self.region.difference(union).area,
            "overlap_mm2": faces[0].intersection(faces[1]).area,
            "area_error_mm2": abs(sum(face.area for face in faces) - self.region.area),
        }
        if any(value > area_tolerance for value in metrics.values()):
            return {"failure": "partition_violation", "coordinates_mm": proposal, **metrics}
        return {
            "seam_mm": proposal,
            "seam_sagitta_mm": sagitta,
            "face_areas_mm2": [face.area for face in faces],
            **metrics,
        }


def fixture() -> SeamTrial:
    bottom, top = (600, 0), (600, 800)
    return SeamTrial(
        Polygon([(0, 0), (1200, 0), (1200, 800), (0, 800)]),
        (bottom, top),
        (top, (0, 800), (0, 0), bottom),
        (bottom, (1200, 0), (1200, 800), top),
    )


def run_cases() -> dict:
    trial = fixture()
    bottom, top = trial.seam
    cases = {
        "complementary": (bottom, (648, 240), (636, 530), top),
        "moved_node": ((601, 0), (648, 240), top),
        "crossing": (bottom, (700, 600), (500, 400), (700, 200), top),
        "boundary_touch": (bottom, (0, 400), top),
        "collinear_vertices": (bottom, (600, 400), top),
    }
    return {name: trial.evaluate(path, area_tolerance=0) for name, path in cases.items()}


if __name__ == "__main__":
    print(json.dumps(run_cases(), indent=2))
