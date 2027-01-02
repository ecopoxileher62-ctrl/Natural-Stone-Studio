"""Concurrent candidate evaluation with ordered owner and RNG dependencies."""
from collections import defaultdict
from itertools import chain
import numpy as np
from shapely.geometry import LineString


def reserve_random(rng, profile, original):
    """Reserve precisely the draws used by the frozen fill and style families."""
    state = rng.bit_generator.state
    for _ in range(18):
        rng.uniform(.35, .90)
    if np.linalg.norm(np.asarray(original[-1])-original[0]) >= 1e-6:
        for _ in range(6):
            rng.uniform(.30, .92)
            rng.multivariate_normal(np.zeros(7), np.asarray(profile['second_moment']))
    return state, rng.bit_generator.state


def evaluate(index, edge, rings, before, rules, style, net, limits, tail=None):
    from shared_seam_runtime import redistributed, shallow_bow, try_choices
    from planar_joint import shoulders, profile_arcs
    import seam_curvature
    lines = {}
    incident = {}
    for owner, entries in rings.items():
        incident[owner] = list(entries)
        lines.update(entries)
    original = edge['points']
    if tail is None:
        choices = chain(redistributed(original, before['straight_run']),
                        shallow_bow(original, rules, style))
        rejected = defaultdict(int)
    else:
        profile, states, rejected = tail
        rng = np.random.default_rng()
        rng.bit_generator.state = states[0]
        candidates = seam_curvature.candidates_for_seam(original, profile, rng, rules)
        if rng.bit_generator.state != states[1]:
            raise RuntimeError("Frozen candidate RNG sequence changed")
        choices = chain(candidates[:20], candidates[-6:], shoulders(original, rules),
                        profile_arcs(original, rules))
    selected, change, trace = try_choices(choices, lines, incident, index, edge, before,
                                           rules, style, limits, net, True, rejected)
    return selected, change, rejected


def parallel_choices(edges, lines, incident, metrics, rules, style, net, limits,
                     profile, seed, rng, pool, progress):
    """Only disjoint rings can run ahead. Publish changes in source edge order."""
    from planar_speed import local_search_input, frozen_search_task
    from shared_seam_runtime import _frozen_reselect
    todo = [i for i,m in metrics.items() if not m['passed']]
    parents, last = {}, {}
    for i in todo:
        owners = edges[i]['owners']
        parents[i] = sorted({last[o] for o in owners if o in last})
        for o in owners:
            last[o] = i
    first, tails, results, searches = {}, {}, {}, {}

    def submit(i, tail=None):
        # New dicts contain only immutable LineStrings. The pool serializer
        # may run later, after unrelated entries in lines have changed.
        rings = {o: {j: lines[j] for j in incident[o]} for o in edges[i]['owners']}
        return pool.submit(evaluate, i, edges[i], rings, metrics[i], rules, style,
                           net, limits, tail)

    def commit(i, result):
        selected, change, rejected = result
        edge = edges[i]
        ready = searches.pop(i)
        if selected is None:
            selected = _frozen_reselect(edges, lines, incident, i, edge, profile, seed,
                                        rules, style, net, limits, ready)
            if selected is not None:
                change = dict(edge=i, owners=edge['owners'], start=edge['points'][0],
                              before=metrics[i]['failures'], family='frozen_reselect',
                              attempt=len(rejected)+1)
        if selected is not None:
            ready.cancel()
            lines[i] = LineString(selected)
        results[i] = selected, change, rejected

    for rank,i in enumerate(todo):
        if edges[i].get('source_interval') is not None:
            raise ValueError('Cannot modify a native wall as an interior seam')
        if progress and rank%32 == 0:
            progress(f"共享缝候选（{rank}/{len(todo)}）")
        for j in parents[i]:
            if j not in results:
                commit(j, tails.pop(j).result())
        for j, job in list(tails.items()):
            if job.done() and searches[j].done():
                commit(j, tails.pop(j).result())
        for j in todo[rank:rank+32]:
            if j not in first and all(k in results for k in parents[j]):
                first[j] = submit(j)
        # Frozen search takes only the unmodified layout. Recheck both
        # owners against current lines before publishing any result.
        for j in todo[rank:rank+8]:
            if j not in searches:
                subset, local = local_search_input(edges, incident, j)
                task = subset, local, profile, seed, net, limits
                searches[j] = pool.submit(frozen_search_task, task)
        result = first.pop(i).result()
        if result[0] is not None:
            commit(i, result)
        else:
            states = reserve_random(rng, profile, edges[i]['points'])
            tails[i] = submit(i, (profile, states, result[2]))
    for i,job in tails.items():
        commit(i, job.result())
    return results
