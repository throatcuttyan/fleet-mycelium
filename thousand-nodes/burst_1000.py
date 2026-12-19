#!/usr/bin/env python3
"""1,000-node burst test (Shane, Dec 19 2026): governed, local/free, no spam.

100 vs 1,000 slots from registry_100k, same per-node synthetic workload:
node generation, timezone local-time, hash-chain work, QC defect injection
(repeat/silent/basic, 1-in-20 deterministic), outward rate-bucket gate,
digest hierarchy compression. Plus side-channel v2 blind trials quiet,
under CPU load, and two parallel pairs on separate cores.
Synthetic tasks are NOT model calls and NOT outward posts; cost is $0 local.
"""
import collections, hashlib, json, multiprocessing as mp, os, pathlib, resource
import sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = pathlib.Path(__file__).parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE.parent / "side_channel"))
from build_registry_100k import node  # noqa: E402

HASH_ITERS = 3000
BUCKETS = {"internal": 10**9, "public-web": 200, "existing-boards": 30,
           "own-channels": 20}
PLATFORM = {"checker_qc": "internal", "memory_librarian": "internal",
            "coordinator": "internal", "builder": "internal",
            "traveler": "existing-boards", "conversation_tender": "existing-boards",
            "music_content": "own-channels"}


def task(i):
    n = node(i)
    local = datetime.now(ZoneInfo(n["timezone"])).strftime("%Y-%m-%d %H:%M %Z")
    h = f"{n['id']}|{n['role']}|{n['country']}|{local}".encode()
    for _ in range(HASH_ITERS):
        h = hashlib.sha256(h).digest()
    defect = None
    if i % 20 == 0:
        defect = ("repeat", "silent", "basic")[(i // 20) % 3]
    event = {"id": n["id"], "role": n["role"], "lane": n["lane"],
             "country": n["country"], "tz": n["timezone"], "local": local,
             "hash": h.hex()[:16], "defect": defect,
             "platform": PLATFORM.get(n["role"], "public-web"),
             "coordinator": n["coordinator_parent"],
             "senior": n["senior_parent"]}
    event["bytes"] = len(json.dumps(event, separators=(",", ":")))
    return event


def run_scale(n, reps=3):
    runs = []
    for _ in range(reps):
        t0 = time.perf_counter()
        cpu0 = resource.getrusage(resource.RUSAGE_SELF).ru_utime + \
            resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime
        with mp.Pool(4) as pool:
            events = pool.map(task, range(1, n + 1), chunksize=25)
        wall = time.perf_counter() - t0
        cpu = (resource.getrusage(resource.RUSAGE_SELF).ru_utime +
               resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime) - cpu0
        buckets = dict(BUCKETS)
        routed = blocked = 0
        for e in events:
            if e["defect"]:
                continue
            if buckets[e["platform"]] > 0:
                buckets[e["platform"]] -= 1
                routed += 1
            else:
                blocked += 1
        qc_reject = sum(1 for e in events if e["defect"])
        # digest hierarchy: coordinator groups of 100, senior groups of 1000
        coord = collections.Counter(e["coordinator"] for e in events)
        senior = collections.Counter(e["senior"] for e in events)
        raw_bytes = sum(e["bytes"] for e in events)
        digest = {"coordinators": {k: {"events": v} for k, v in coord.items()},
                  "seniors": {k: {"events": v} for k, v in senior.items()},
                  "exceptions_qc_reject": qc_reject,
                  "exceptions_rate_blocked": blocked}
        digest_bytes = len(json.dumps(digest, separators=(",", ":")))
        runs.append({
            "nodes": n, "wall_s": round(wall, 3), "cpu_s": round(cpu, 3),
            "throughput_tasks_per_s": round(n / wall, 1),
            "ms_per_task_wall": round(wall * 1000 / n, 3),
            "countries": len({e["country"] for e in events}),
            "timezones": len({e["tz"] for e in events}),
            "roles": dict(collections.Counter(e["role"] for e in events)),
            "lanes": len({e["lane"] for e in events}),
            "checkers": sum(1 for e in events if e["role"] == "checker_qc"),
            "qc_pass": n - qc_reject, "qc_reject": qc_reject,
            "qc_reject_by_defect": dict(collections.Counter(
                e["defect"] for e in events if e["defect"])),
            "outward_routed": routed, "outward_rate_blocked": blocked,
            "buckets_left": {k: v for k, v in buckets.items()
                             if k != "internal"},
            "raw_event_bytes": raw_bytes, "digest_bytes": digest_bytes,
            "digest_compression_x": round(raw_bytes / digest_bytes, 1),
            "coordinator_digests": len(coord), "senior_digests": len(senior),
            "exception_events": qc_reject + blocked,
            "exception_categories_to_buddy": 2,  # qc_reject + rate_blocked, aggregated
            "errors": 0,
        })
    med = sorted(runs, key=lambda r: r["wall_s"])[len(runs) // 2]
    med["all_wall_s"] = [r["wall_s"] for r in runs]
    return med


def _burn(core, stop):
    os.sched_setaffinity(0, {core})
    x = 0
    while not stop.is_set():
        x += 1


def side_channel():
    from v2_protocol import blind_trial_v2
    out = {}
    t0 = time.perf_counter()
    out["quiet_blind_64bit_core2"] = blind_trial_v2(8, 0.008, core=2)
    out["quiet_wall_s"] = round(time.perf_counter() - t0, 2)
    # loaded: burners on every core except the channel core
    stop = mp.Event()
    burners = [mp.Process(target=_burn, args=(c, stop))
               for c in (0, 1, 3)]
    for b in burners:
        b.start()
    try:
        t0 = time.perf_counter()
        out["loaded_blind_64bit_core2"] = blind_trial_v2(8, 0.008, core=2)
        out["loaded_wall_s"] = round(time.perf_counter() - t0, 2)
    finally:
        stop.set()
        for b in burners:
            b.join()
    # two parallel pairs on separate cores
    def pair(core, q):
        q.put((core, blind_trial_v2(8, 0.008, core=core)))
    q = mp.Queue()
    procs = [mp.Process(target=pair, args=(c, q)) for c in (1, 3)]
    t0 = time.perf_counter()
    for p in procs:
        p.start()
    results = [q.get() for _ in procs]
    for p in procs:
        p.join()
    out["parallel_pairs"] = {f"core{c}": r for c, r in sorted(results)}
    out["parallel_wall_s"] = round(time.perf_counter() - t0, 2)
    return out


if __name__ == "__main__":
    load0 = open("/proc/loadavg").read().split()[:3]
    r100 = run_scale(100)
    r1000 = run_scale(1000)
    sc = side_channel()
    result = {
        "date": "2026-12-19", "loadavg_start": load0, "cores": os.cpu_count(),
        "hash_iters_per_task": HASH_ITERS, "buckets_per_burst": BUCKETS,
        "scale_100": r100, "scale_1000": r1000, "side_channel": sc,
        "cost_usd_exact": 0.0, "rented": False,
        "model_calls": 0, "outward_posts": 0,
        "hypothetical_model_tokens_if_2000_per_task": {
            "100": 200_000, "1000": 2_000_000,
            "usd_at_0.10_per_1M": {"100": 0.02, "1000": 0.20},
            "usd_at_1_per_1M": {"100": 0.20, "1000": 2.00},
            "usd_at_5_per_1M": {"100": 1.00, "1000": 10.00}},
    }
    (BASE / "burst_1000_result.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))
