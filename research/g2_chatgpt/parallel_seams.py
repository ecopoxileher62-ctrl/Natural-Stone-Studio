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
    """Speculate on unchanged rings. Publish changes in source edge order."""
    from planar_speed import local_search_input, frozen_search_task
    from shared_seam_runtime import _frozen_reselect
    todo = [i for i,m in metrics.items() if not m['passed']]
    versions = defaultdict(int)
    jobs, searches, results = {}, {}, {}
    predictor = np.random.default_rng()
    for rank, i in enumerate(todo):
        if progress and rank % 32 == 0:
            progress(f"共享缝候选（{rank}/{len(todo)}）")
        predictor.bit_generator.state = rng.bit_generator.state
        for j in todo[rank:rank+12]:
            edge = edges[j]
            if edge.get("source_interval") is not None:
                raise ValueError("Cannot modify a native wall as an interior seam")
            key = tuple(versions[o] for o in edge["owners"]), predictor.bit_generator.state
            if j not in jobs or jobs[j][0] != key:
                if j in jobs:
                    jobs[j][2].cancel()
                states = reserve_random(predictor, profile, edge["points"])
                rings = {o: {k: lines[k] for k in incident[o]} for o in edge["owners"]}
                job = pool.submit(trial, j, edge, rings, metrics[j], rules, style,
                                  net, limits, profile, states)
                jobs[j] = key, states[1], job
            else:
                predictor.bit_generator.state = jobs[j][1]
            if j not in searches:
                subset, local = local_search_input(edges, incident, j)
                searches[j] = pool.submit(frozen_search_task,
                                           (subset, local, profile, seed, net, limits))

        # Only publish the front job. All following predictions are checked
        # against both owner versions and the full RNG state on every pass.
        key, predicted, job = jobs.pop(i)
        (selected, change, rejected), consumed = job.result()
        if consumed:
            rng.bit_generator.state = predicted
        edge = edges[i]
        ready = searches.pop(i)
        if selected is None:
            selected = _frozen_reselect(edges, lines, incident, i, edge, profile, seed,
                                        rules, style, net, limits, ready)
            if selected is not None:
                change = dict(edge=i, owners=edge["owners"], start=edge["points"][0],
                              before=metrics[i]["failures"], family="frozen_reselect",
                              attempt=len(rejected)+1)
        if selected is not None:
            ready.cancel()
            lines[i] = LineString(selected)
            for owner in edge["owners"]:
                versions[owner] += 1
        results[i] = selected, change, rejected
    return results


def trial(index, edge, rings, before, rules, style, net, limits, profile, states):
    args = index, edge, rings, before, rules, style, net, limits
    first = evaluate(*args)
    if first[0] is not None:
        return first, False
    return evaluate(*args, (profile, states, first[2])), True
