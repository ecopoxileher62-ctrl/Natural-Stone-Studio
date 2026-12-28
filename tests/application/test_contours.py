"""Small geometry-only cases, independent of any customer project."""
from io import StringIO
import unittest
import ezdxf
from . import _bootstrap
from nss_app.services import planar


def drawing(build):
    doc = ezdxf.new("R2010", units=4)
    build(doc.modelspace())
    stream = StringIO()
    doc.write(stream)
    return stream.getvalue().encode(doc.output_encoding)


def split_rectangle(m):
    corners = [(0,0),(7000,0),(7000,5000),(0,5000)]
    for i,j in [(3,2),(0,1),(2,1),(0,3)]:
        m.add_line(corners[i], corners[j])


class ContourTests(unittest.TestCase):
    def test_compound_loop_is_not_four_disjoint_paths(self):
        def build(m):
            split_rectangle(m)
            m.add_circle((3500,2500),1400)
            m.add_lwpolyline([(3200,2200),(3800,2200),(3500,2800)],close=True)
            m.add_text("title")
        outer, island = planar.inspect(drawing(build))
        self.assertEqual(len(outer["paths"]), 2)
        self.assertEqual(len(outer["entity_handles"]), 5)
        self.assertEqual(len(island["paths"]), 1)
        self.assertEqual(planar._region_domain(island).area, 180000)
        self.assertEqual(len(planar._region_domain(outer).interiors), 1)

    def test_reversed_arcs_form_single_region(self):
        def build(m):
            m.add_arc((0,0), 2000, 0, 180)
            m.add_arc((0,0), 2000, 180, 360)
        region, = planar.inspect(drawing(build))
        ring, = region["paths"]
        self.assertEqual(ring[0], ring[-1])
        self.assertAlmostEqual(region["outer_area_mm2"], planar._region_domain(region).area, places=4)

    def test_do_not_bridge_small_gaps_or_drop_extra_lines(self):
        def build(m):
            split_rectangle(m)
            m.add_line((0,0),(600,0),dxfattribs={"layer":"guide"})
        raw = drawing(build)
        with self.assertRaises(ValueError):
            planar.inspect(raw)
        self.assertEqual(len(planar.inspect(planar.calculation_view(raw,layers=["0"]))),1)
        for layers in ([],["missing"]):
            with self.assertRaises(ValueError):
                planar.calculation_view(raw,layers=layers)
        with self.assertRaises(ValueError):
            planar.inspect(drawing(lambda m:m.add_lwpolyline([(0,0),(3000,0),(3000,2000),(0,2000),(0,.001)])))


class MixedEntityTests(unittest.TestCase):
    def test_same_layer_guide_requires_explicit_exclusion(self):
        handles = []
        def build(space):
            space.add_lwpolyline([(0,0),(5000,0),(5000,4000),(0,4000)], close=True)
            space.add_circle((2000,2000),400)
            handles.append(space.add_line((-100,2000),(5100,2000)).dxf.handle)
        raw = drawing(build)
        with self.assertRaises(ValueError):
            planar.inspect(planar.calculation_view(raw, layers=["0"]))
        regions = planar.inspect(planar.calculation_view(raw, layers=["0"], excluded=handles))
        self.assertEqual(len(regions), 1)
        self.assertEqual(len(regions[0]["hole_loops"]), 1)
        with self.assertRaisesRegex(ValueError, "编号"):
            planar.calculation_view(raw, layers=["0"], excluded=["FFFFF"])
