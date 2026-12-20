from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ._bootstrap import REPO_ROOT
from nss_app.services import fabrication

SAMPLE = (REPO_ROOT / "development/records/G3-83/trial/NSS-run-db65f1ef290a"
          / "result")


def envelopes():
    regions = []
    for path in sorted(SAMPLE.glob("region-*/g1-result-envelope.json")):
        data = json.loads(path.read_text(encoding="utf8"))
        regions.append({"region": int(path.parent.name.split("-")[1]),
                        "geometry": data["payload"]["geometry"]})
    return regions


class FaceRebuildTests(unittest.TestCase):
    """The ring of a face is rebuilt from the seams the engine wrote."""

    def test_every_face_gets_its_ring_back(self) -> None:
        for region in envelopes():
            geometry = region["geometry"]
            faces = fabrication.region_faces(geometry, region["region"])
            self.assertEqual(len(faces), len(geometry["faces"]))
            stored = {face["id"]: face["area_mm2"] for face in geometry["faces"]}
            for face in faces:
                self.assertAlmostEqual(face["area_mm2"], stored[face["id"]], places=6)

    def test_the_numbers_of_a_version_are_unique(self) -> None:
        records = fabrication.records_from_regions(envelopes())
        numbers = [record["number"] for record in records]
        self.assertEqual(len(numbers), len(set(numbers)))
        # The number on the paving is the grade and a serial, and the
        # serial runs through the whole version, so the numbers stay
        # unique even when the version has several regions.
        self.assertTrue(all(number[0] in "PMSX" for number in numbers))
        self.assertTrue(all(number[1:].isdigit() for number in numbers))

    def test_the_number_stays_inside_its_stone(self) -> None:
        for record in fabrication.records_from_regions(envelopes()):
            height = fabrication.number_height(record)
            across = min(record["width_mm"], record["length_mm"])
            self.assertGreater(across, 0.0)
            self.assertLessEqual(height * 3.2 * len(record["number"]),
                                 across * 1.02)
            self.assertGreaterEqual(height, fabrication.NUMBER_HEIGHT_MIN_MM)
            self.assertLessEqual(height, fabrication.NUMBER_HEIGHT_MAX_MM)

    def test_the_boundary_comes_back_as_a_closed_ring(self) -> None:
        for region in envelopes():
            rings = fabrication.boundary_rings(region["geometry"])
            self.assertTrue(rings)
            for ring in rings:
                self.assertGreaterEqual(len(ring), 3)
                self.assertAlmostEqual(ring[0][0], ring[-1][0], places=6)
                self.assertAlmostEqual(ring[0][1], ring[-1][1], places=6)


class ShapeIndexTests(unittest.TestCase):
    """Same outline and same machining signature means one detail drawing."""

    def test_the_same_outline_with_two_signatures_stays_two_shapes(self) -> None:
        ring = [[0.0, 0.0], [100.0, 0.0], [100.0, 100.0], [0.0, 100.0]]
        first = fabrication.stone_records([{"faces": [{"number": "M01", "region": 1,
                                                       "grade": "M", "ring": ring}]}])
        second = fabrication.stone_records([{"faces": [{"number": "M02", "region": 1,
                                                        "grade": "M", "ring": ring}]}])
        plain = fabrication.shape_index(first)
        self.assertEqual(len(plain), 1)
        signed = fabrication.shape_index(first + second,
                                         lambda record: "A" if record["number"] == "M01" else "B")
        self.assertEqual(len(signed), 2)

    def test_a_rotated_outline_is_the_same_shape(self) -> None:
        ring = [[0.0, 0.0], [100.0, 0.0], [100.0, 100.0], [0.0, 100.0]]
        turned = [[0.0, 100.0], [0.0, 0.0], [100.0, 0.0], [100.0, 100.0]]
        records = fabrication.stone_records([
            {"faces": [{"number": "M01", "region": 1, "grade": "M", "ring": ring}]},
            {"faces": [{"number": "M02", "region": 1, "grade": "M", "ring": turned}]}])
        index = fabrication.shape_index(records)
        self.assertEqual(len(index), 1)
        entry = list(index.values())[0]
        self.assertEqual(entry["count"], 2)

    def test_the_statistics_add_up(self) -> None:
        records = fabrication.records_from_regions(envelopes())
        index = fabrication.shape_index(records)
        stats = fabrication.statistics(records, index,
                                        {"kerf_mm": 3.0, "allowance_mm": 5.0})
        self.assertEqual(stats["stones"], len(records))
        self.assertEqual(stats["shapes"], len(index))
        self.assertAlmostEqual(sum(row["area_mm2"] for row in stats["regions"].values()),
                               stats["total_area_mm2"], places=3)
        for row in stats["regions"].values():
            self.assertGreater(row["stock_mm2"], row["area_mm2"])


class ExportTests(unittest.TestCase):
    """The three files of a delivery describe the same stones."""

    def test_the_construction_drawing_numbers_every_stone_once(self) -> None:
        import ezdxf

        regions = envelopes()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "construction.dxf"
            report = fabrication.write_construction_dxf(regions, path)
            records = fabrication.records_from_regions(regions)
            self.assertEqual(report["faces"], len(records))
            document = ezdxf.readfile(path)
            space = document.modelspace()
            texts = [entity.dxf.text for entity in space if entity.dxftype() == "TEXT"]
            self.assertEqual(len(texts), len(records))
            self.assertEqual(len(set(texts)), len(records))
            layers = {entity.dxf.layer for entity in space}
            self.assertEqual(layers, {"0A-景观主线", "OF-填充", "0F-铺装编号"})
            colors = {layer.dxf.name: layer.dxf.color for layer in document.layers}
            self.assertEqual(colors["0A-景观主线"], 4)
            self.assertEqual(colors["OF-填充"], 251)
            self.assertEqual(colors["0F-铺装编号"], 7)

    def test_the_detail_sheet_and_the_index_describe_the_same_shapes(self) -> None:
        import ezdxf

        records = fabrication.records_from_regions(envelopes())
        index = fabrication.shape_index(records)
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder) / "detail.dxf"
            fabrication.write_detail_sheet(index, sheet)
            document = ezdxf.readfile(sheet)
            outlines = [entity for entity in document.modelspace()
                        if entity.dxf.layer == "0A-景观主线"]
            self.assertEqual(len(outlines), len(index))
            csv_path = fabrication.write_number_index(records, index,
                                                      Path(folder) / "index.csv")
            rows = csv_path.read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(len(rows) - 1, len(records))
            self.assertEqual(rows[0].split(",")[0], "编号")

    def test_the_statistics_csv_carries_the_totals(self) -> None:
        records = fabrication.records_from_regions(envelopes())
        index = fabrication.shape_index(records)
        stats = fabrication.statistics(records, index, {"kerf_mm": 3.0, "allowance_mm": 5.0})
        with tempfile.TemporaryDirectory() as folder:
            path = fabrication.write_statistics_csv(stats, Path(folder) / "stats.csv")
            text = path.read_text(encoding="utf-8-sig")
        self.assertIn("石材总数", text)
        self.assertIn(str(stats["stones"]), text)


if __name__ == "__main__":
    unittest.main()
