"""One-time recording tool. Never replaces or refreshes an existing lock."""
from field_locked import HOME,ROOT,LOCK,ARCHIVE,digest,json,version
from pathlib import Path


def record():
    if LOCK.exists():raise FileExistsError(LOCK)
    names="""field_generator field_balance field_joint field_limits field_coupled field_pipeline field_sample
    field_locked field_style ring_edges stock_fit_continuous dxf_output_gate probe_frozen_machining
    check_machining_overlay resolve_p05 check_neighbours audit_fixed_rings curve_machining""".split()
    files=[HOME/(s+'.py') for s in names]
    files.extend([ARCHIVE,HOME/'a-field/style.json',ROOT/'references/originals/A/REF-A-original.webp',
                  HOME.parent/'G0-REF-PROBE/diagnostics/A-regions.json'])
    cases=[]
    for seed in range(43,48):
        path=LOCK.parent/'locked'/str(seed)
        report=json.loads((path/'audit.json').read_bytes())
        data=json.loads((path/'geometry.json').read_bytes())
        assert not report['failures'] and not report['net_blocked']
        assert report['algorithm']=='A-field-1.0' and not report['construction_released']
        files.extend(p for p in path.iterdir() if p.is_file())
        if seed<=45:
            files.extend(p for p in (LOCK.parent/'joint'/str(seed)).iterdir() if p.is_file())
        cases.append(dict(params=[data[k] for k in ('width','height','stones','seed')],
                          base_edges=report['base_edges'],output_edges=report['output_edges']))
    lock=dict(release='A-field-1.0',scope='A rectangular visual samples only',
              source_commit='d64bce57957ae0a5a899c018199ae44408957a84',
              accepted_visual_inputs=[43,44,45],holdout=[46,47],construction_released=False,
              python=[3,12],packages={name:version(name) for name in ('numpy','scipy','shapely','Pillow','ezdxf')},
              cases=cases,files={p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files)})
    with LOCK.open('x',encoding='utf8') as f:
        json.dump(lock,f,indent=2)
        f.write('\n')


if __name__=='__main__':
    record()
