"""Run after matrix.py. Use original boundaries and the desktop service."""
from matrix import run, root, base, controls, ThreadPoolExecutor

curves = root.parents[1]/'G0-CURVE-SUPPORT/work/curve-inputs'
fixtures = root.parents[3]/'application/fixtures'
cases = [(f'{style}{l}',style,[l,w],{},base)
         for l,w in [(1800,1200),(1500,1000),(1200,1200)]
         for style in 'ABCDE' if (style,l)!=('B',1200)]
for style,source in zip('ABCDEAB',[
        curves/'arc.dxf',curves/'concave_hole.dxf',curves/'bulge.dxf',
        curves/'ellipse.dxf',curves/'spline.dxf',fixtures/'single_region_with_hole.dxf',
        fixtures/'two_small_regions.dxf'],strict=True):
    cases.append((source.stem,style,[1200,1200],controls['variable' if style in 'ABD' else 'equal'],source))

if __name__ == '__main__':
    import os
    os.environ['NSS_FIXED_SEED_TEST']='1'
    if (root/'extended.started').exists():
        raise SystemExit('Already started')
    (root/'extended.started').write_text('Seed 43 only')
    with ThreadPoolExecutor(7) as pool:
        list(pool.map(run, [c for c in cases if not (root/c[0]).exists()]))
