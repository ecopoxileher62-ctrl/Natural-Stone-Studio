from pathlib import Path
src=Path(__file__).with_name('check.py').read_text(encoding='utf-8-sig')
exec(src.split('stats =')[0])
keys=[i for i,e in enumerate(edges) if len(e['owners'])==2][:6]
tasks=[]
for i in keys:
    subset, local=planar_speed.local_search_input(edges,incident,i)
    tasks.append((subset,local,profile,seed,net,limits))
tasks.append((*tasks[0][:-2],[1200.,900.],dict(limits,maximum_length_mm=1200.,maximum_width_mm=900.)))
planar_speed._init_score(style,plan['reference_long_mm'],large_band_upper_mm(*net))
def scores(clear):
    values=[]
    for task in tasks:
        if clear:
            planar_speed._worker_scores.clear()
        chosen,truncated=planar_speed.frozen_search_task(task)
        assert not truncated
        values.append(chosen)
    return values
cold=scores(True)
planar_speed._worker_scores.clear()
assert cold==scores(False)==scores(False)
print('7 fresh and repeated searches exact',len(planar_speed._worker_scores))
planar_speed.set_largest_board(style,plan['reference_long_mm']*0.9,large_band_upper_mm(*net))
assert not planar_speed._worker_scores
print('grading change cleared scores')
