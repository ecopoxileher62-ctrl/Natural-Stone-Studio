"""Concurrent candidate evaluation with ordered owner and RNG dependencies."""
from collections import defaultdict
from itertools import chain, islice
from multiprocessing.shared_memory import SharedMemory
from time import perf_counter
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
            # Only reserve the seven standard normal draws. The worker
            # still applies the full covariance transform to every actual
            # candidate and verifies the resulting RNG state.
            rng.standard_normal(7)
    return state, rng.bit_generator.state


def _timed(start, fn, args):
    import os
    from time import process_time
    t, c = perf_counter(), process_time()
    result = fn(*args)
    end, cpu = perf_counter(), process_time()-c
    name = 'trial' if fn is _shared_trial else fn.__name__
    if name == 'trial' and any(x is not None for x in args[-1]):
        name = 'replay'
    from multiprocessing.reduction import ForkingPickler
    print("WIRE",name,len(ForkingPickler.dumps(args)),len(ForkingPickler.dumps(result)),flush=True)
    print("LOAD",os.getpid(),name,start,t,end,cpu,flush=True)
    return result


def parallel_choices(edges, lines, incident, metrics, rules, style, net, limits,
                     profile, seed, rng, pool, progress):
    """Keep one private coordinate slot per live edge, scoped to this run."""
    import os
    arena = None
    if os.environ.get("NSS_INLINE_HISTORY") != "1":
        try:
            arena = SharedMemory(create=True, size=_WINDOW * _SLOT_SIZE)
        except OSError:
            pass  # Inline transport is always lossless.
    try:
        return _coordinate(edges, lines, incident, metrics, rules, style, net, limits,
                           profile, seed, rng, pool, progress, arena)
    finally:
        if arena is not None:
            arena.close()
            arena.unlink()


_WINDOW = 8
_SLOT_SIZE = 512 * 1024


class Prefix(list):
    """A selected candidate ended this phase. The tail has not been tested."""


def _map_coordinates(history, convert):
    return [None if phase is None else type(phase)(
        None if item is None else (item[0], convert(item[1]), item[2])
        for item in phase) for phase in history]


def _shared_trial(slot, *args):
    """Only raw binary64 coordinates enter shared memory. No object decoding."""
    name, index = slot
    try:
        block = SharedMemory(name=name)
    except OSError:
        # Rebuild from the supplied RNG snapshot without shared history.
        return trial(*args[:-1], (None, None, None))
    offset = index * _SLOT_SIZE
    cursor = 0

    def read(raw):
        if isinstance(raw, bytes):
            return raw
        start, size = raw
        return bytes(block.buf[offset+start:offset+start+size])

    def write(raw):
        nonlocal cursor
        size = len(raw)
        if cursor + size > _SLOT_SIZE:
            return raw
        start = cursor
        block.buf[offset+start:offset+start+size] = raw
        cursor += size
        return start, size

    try:
        # Read all prior bytes before overwriting the same slot on a replay.
        replay = _map_coordinates(args[-1], read)
        result, consumed, history = trial(*args[:-1], replay)
        return result, consumed, _map_coordinates(history, write)
    finally:
        block.close()


def _coordinate(edges, lines, incident, metrics, rules, style, net, limits,
                profile, seed, rng, pool, progress, arena):
    """Speculate on unchanged rings. Publish changes in source edge order."""
    from planar_speed import local_search_input, frozen_search_task
    from shared_seam_runtime import _frozen_reselect
    import os
    priority = os.environ.get("NSS_PRIMARY_FIRST") == "1"
    submit = pool.submit
    if os.environ.get("NSS_PROFILE_QUEUE") == "1":
        def submit(fn, *args):
            return pool.submit(_timed, perf_counter(), fn, args)
    todo = [i for i,m in metrics.items() if not m['passed']]
    stats = defaultdict(int)
    versions = defaultdict(tuple)
    projections = {}

    def project_ready(index, future, changed, revisions):
        # A future publishes one immutable outcome. Drop stale predictions
        # when a replacement completes and release each entry at commit.
        item = projections.get(index)
        if item is None or item[0] is not future:
            shape = LineString(future.result()[0][0])
            item = projections[index] = (future, shape, shape.wkb)
        project(index, item[1], changed, revisions, item[2])


    def project(index, shape, changed, revisions, raw=None):
        # A prediction and its later commit must match every changed edge
        # byte-for-byte, including order. A revision count alone is unsafe.
        changed[index] = shape
        token = (index, shape.wkb if raw is None else raw)
        for owner in edges[index]["owners"]:
            revisions[owner] = revisions[owner] + (token,)
    jobs, searches, results = {}, {}, {}
    predictor = np.random.default_rng()
    for rank, i in enumerate(todo):
        if progress and rank % 32 == 0:
            progress(f"共享缝候选（{rank}/{len(todo)}）")
        predictor.bit_generator.state = rng.bit_generator.state
        front_replay = None
        projected = {}
        revisions = versions.copy()
        window = todo[rank:rank+_WINDOW]
        for position, j in enumerate(window, rank):
            edge = edges[j]
            if edge.get("source_interval") is not None:
                raise ValueError("Cannot modify a native wall as an interior seam")
            key = tuple(revisions[o] for o in edge["owners"]), predictor.bit_generator.state
            if j in jobs:
                old, _, pending = jobs[j]
                # An accepted phase-zero repair never reads RNG. If both
                # rings are current, keep it even across an RNG correction
                # and stop predicting draws it will never consume.
                if old[0] == key[0] and pending.done() and not pending.result()[1]:
                    stats["draws_avoided"] += 1
                    jobs[j] = key, key[1], pending
                    project_ready(j, pending, projected, revisions)
                    continue
            if j not in jobs or jobs[j][0] != key:
                states = reserve_random(predictor, profile, edge["points"])
                replay = (None, None, None)
                if j in jobs:
                    old, _, pending = jobs[j]
                    # Coalesce invalidations while the previous job runs.
                    # Only the front job can publish or advance the real RNG.
                    if j != i and not pending.done():
                        continue
                    same_rng = old[1] == key[1]
                    stats["invalid_owner"] += old[0] != key[0]
                    stats["invalid_rng"] += not same_rng
                    start = perf_counter()
                    _, _, previous = pending.result()
                    stats["pending_wait"] += perf_counter() - start
                    unchanged = {o for o, a, b in zip(edge["owners"], old[0], key[0]) if a == b}
                    replay = (retain(previous[0], unchanged, stats),
                              retain(previous[1], unchanged, stats) if same_rng else None,
                              retain(previous[2], unchanged, stats))
                rings = {o: {k: projected.get(k, lines[k]) for k in incident[o]} for o in edge["owners"]}
                stats["submitted"] += 1
                args = (j, edge, rings, metrics[j], rules, style, net, limits,
                        profile, states, replay)
                # Absolute positions are unique modulo the window while live.
                # Previous jobs are consumed above before any slot is reused.
                if j == i and any(part is not None for part in replay):
                    # No other consumer needs this edge after commit. While
                    # pool workers process later seams, replay the invalidated
                    # front locally instead of joining the back of their queue.
                    front_replay = args
                    job = None
                elif arena is None:
                    job = submit(trial, *args)
                else:
                    job = submit(_shared_trial, (arena.name, position % _WINDOW), *args)
                jobs[j] = key, states[1], job
            else:
                predictor.bit_generator.state = jobs[j][1]
                future = jobs[j][2]
                if future.done() and future.result()[0][0] is not None:
                    project_ready(j, future, projected, revisions)
            if not priority and j not in searches:
                subset, local = local_search_input(edges, incident, j)
                searches[j] = submit(frozen_search_task,
                                     (subset, local, profile, seed, net, limits))

        # Experimental mode queues primary work first and only defers
        # fallback for an already successful prediction. Recheck on commit.
        upcoming_edges = window if priority else todo[rank+_WINDOW:rank+_WINDOW+2]
        for upcoming in upcoming_edges:
            if upcoming in searches:
                continue
            if priority:
                future = jobs[upcoming][2]
                if future is not None and future.done() and future.result()[0][0] is not None:
                    continue
            subset, local = local_search_input(edges, incident, upcoming)
            searches[upcoming] = submit(frozen_search_task,
                (subset, local, profile, seed, net, limits))

        # Only publish the front job. All following predictions are checked
        # against both owner versions and the full RNG state on every pass.
        projections.pop(i, None)
        key, predicted, job = jobs.pop(i)
        start = perf_counter()
        if front_replay is None:
            outcome = job.result()
        else:
            stats["inline_replays"] += 1
            outcome = (trial(*front_replay) if arena is None else
                       _shared_trial((arena.name, rank % _WINDOW), *front_replay))
        (selected, change, rejected), consumed, _ = outcome
        stats["front_wait"] += perf_counter() - start
        if consumed:
            rng.bit_generator.state = predicted
        edge = edges[i]
        ready = searches.pop(i, None)
        if selected is None:
            start = perf_counter()
            if ready is None:
                raise RuntimeError("Missing front fallback prediction")
            selected = _frozen_reselect(edges, lines, incident, i, edge, profile, seed,
                                        rules, style, net, limits, ready)
            stats["reselect_seconds"] += perf_counter() - start
            if selected is not None:
                change = dict(edge=i, owners=edge["owners"], start=edge["points"][0],
                              before=metrics[i]["failures"], family="frozen_reselect",
                              attempt=len(rejected)+1)
        if selected is not None:
            if ready is not None:
                ready.cancel()
            else:
                stats['fallback_avoided'] += 1
            project(i, LineString(selected), lines, versions)
        results[i] = selected, change, rejected
    print("prediction", dict(stats), flush=True)
    return results


def trial(index, edge, rings, before, rules, style, net, limits, profile, states, replay):
    from shared_seam_runtime import redistributed, shallow_bow, try_choices
    from planar_joint import shoulders, profile_arcs

    lines = {}
    incident = {}
    for owner, entries in rings.items():
        incident[owner] = list(entries)
        lines.update(entries)
    original = edge["points"]
    rejected = defaultdict(int)
    history = [None, None, None]
    # Only phase 1 consumes random draws. Phases 0 and 2 depend solely
    # on this seam's original geometry and this invocation's fixed rules.
    memo = {}
    def fresh(phase):
        if phase == 0:
            return chain(redistributed(original, before["straight_run"]),
                         shallow_bow(original, rules, style))
        if phase == 1:
            rng = np.random.default_rng()
            rng.bit_generator.state = states[0]
            family = phase_one(original, profile, rng, rules)
            if rng.bit_generator.state != states[1]:
                raise RuntimeError("Frozen candidate RNG sequence changed")
            return family
        return chain(shoulders(original, rules), profile_arcs(original, rules))

    def resume(phase, prefix):
        yield from prefix
        # Only reached if all earlier candidates now fail. Generate the
        # untouched suffix in its original order from the same RNG snapshot.
        yield from islice(fresh(phase), len(prefix), None)

    for phase, choices in enumerate(replay):
        if choices is None:
            choices = fresh(phase)
        elif isinstance(choices, Prefix):
            choices = resume(phase, choices)
        records = []
        selected, change, _ = try_choices(choices, lines, incident, index, edge, before,
                                          rules, style, limits, net, True, rejected, records, memo)
        if selected is not None:
            history[phase] = Prefix(records)
            break
        history[phase] = records
    return (selected, change, rejected), phase != 0, history


def retain(history, unchanged, stats):
    """Retain phase completeness and only unchanged owner predicates."""
    if history is None:
        return None
    stats["replayed_candidates"] += len(history)
    result = type(history)()
    if isinstance(history, Prefix):
        stats["prefix_replays"] += 1
    for item in history:
        if item is None:
            result.append(None)
            continue
        family, raw, checks = item
        kept = {o: v for o, v in checks.items() if o in unchanged}
        stats["retained_checks"] += len(kept)
        result.append((family, raw, kept))
    return result


def phase_one(original, profile, rng, rules):
    """Same ordered geometry as candidates_for_seam[:20] + [-6:].

    Intermediate fill steps only read the straight run and its threshold.
    The complete public verdict is still evaluated by try_choices on the
    final, endpoint-corrected coordinates of every candidate.
    """
    import seam_curvature as sc
    sq = sc.seam_quality
    ratio_limit = float(rules.get("max_straight_run_ratio", sq.LONG_STRAIGHT_RATIO))
    minimum = float(rules.get("long_straight_min_mm", sq.MIN_STONE_WIDTH_MM))
    initial = [tuple(map(float, point)) for point in original]
    out = []
    def measure(points):
        clean = sq._dedupe(sq._array(points))
        return sq.straight_run(clean), max(minimum, ratio_limit * sq.bow_stats(clean)["chord_mm"])
    first = measure(initial)
    for sign in (-1., 1.):
        for strength in (.35, .6, 1.):
            for side in (None, "start", "end"):
                p = initial
                ratio = float(sc.quantiles(profile["sag_quantiles"], rng.uniform(.35, .90)))
                for step in range(6):
                    run, limit = measure(p) if step else first
                    if run["length_mm"] < limit:
                        break
                    use = side or sc._fill_side(p, run)
                    filled = sc._fill_run(p, run, use, sign, ratio * strength)
                    if len(filled) == len(p):
                        break
                    p = filled
                out.append(dict(family="local_fill", points=np.round(np.asarray(p, dtype=float), 5)))
    for factor in (1.05, 1.15):
        out.append(dict(family="depth_scale", points=sc.scale_offsets(original, factor)))
    a, b = np.asarray(original[0], dtype=float), np.asarray(original[-1], dtype=float)
    for double in (False, True):
        for gain in (1., 1.3, .85):
            out.append(dict(family="style_shape", points=sc.natural_seam(
                a, b, profile, rng, double=double, gain=gain)))
    return out
