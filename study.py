import argparse
import json
from pathlib import Path

import numpy as np

from core import eligible, signals, trade
from data import metadata, panels
from archive import MONTHS, MANIFEST_SHA256
from metrics import evaluate


def _scan_with_mask(a, start, swap, spot, ft, fr, rng, mask):
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return

    close = idx.astype(np.int64) + int(start) + 1
    days = close // 1440
    hours = (close % 1440) // 60

    cache = {}

    def fill(j):
        j = int(j)
        if j not in cache:
            cache[j] = trade(a, start, j, ft, fr)
        return cache[j]

    for i in signals(a, mask):
        i = int(i)
        t = int(start) + i + 1
        t_day = t // 1440
        t_hour = (t % 1440) // 60

        pool = idx[(hours == t_hour) & (days != t_day)]

        if pool.size == 0:
            draw = None
        else:
            picks = pool[rng.integers(0, pool.size, size=1000)]
            nets = np.empty(1000, dtype=np.float64)
            for k, j in enumerate(picks):
                nets[k] = fill(j)["net"]
            draw = nets

        result = fill(i)
        row = dict(result)
        row["t"] = t
        row["swap"] = str(swap)
        row["spot"] = str(spot)
        row["controls"] = int(pool.size)
        yield row, draw


def scan(a, start, swap, spot, ft, fr, rng):
    mask = eligible(a, start)
    yield from _scan_with_mask(a, start, swap, spot, ft, fr, rng, mask)


def _json_default(o):
    if hasattr(o, "item"):
        try:
            return o.item()
        except Exception:
            pass
    raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"output directory already exists: {out}")

    pairs, mapping, events = metadata()

    rng = np.random.default_rng(2026122104)

    rows = []
    draws = []
    months_report = {}
    pair_swap_ids = set(pairs.swap_id)

    for month in sorted(MONTHS):
        print(month, flush=True)
        panels_n = 0
        eligible_n = 0
        prev_key = None
        for swap_id, spot_id, start, a, ft, fr in panels(month, pairs, mapping, events):
            sw = str(swap_id)
            sp = str(spot_id)
            key = (sw, sp)
            if prev_key is not None and not (key > prev_key):
                raise AssertionError(
                    f"IDs not strictly increasing in {month}: {key!r} after {prev_key!r}"
                )
            prev_key = key
            panels_n += 1

            mask = eligible(a, start)
            eligible_n += int(mask.sum())

            for row, draw in _scan_with_mask(a, start, sw, sp, ft, fr, rng, mask):
                rows.append(row)
                draws.append(draw)


        months_report[str(month)] = {
            "panels": panels_n,
            "eligible_minutes": eligible_n,
        }

    mapped_swap_ids = pair_swap_ids.intersection(mapping)
    excluded = sorted(pair_swap_ids - mapped_swap_ids)
    alias_count = sum(mapping[name] != name for name in mapped_swap_ids)
    summary = evaluate(rows, draws)

    controls = np.full((len(rows), 1000), np.nan, dtype=np.float64)
    for idx, d in enumerate(draws):
        if d is not None:
            controls[idx, :] = d

    report = {
        "manifest": {
            "sha256": MANIFEST_SHA256,
            "pair_swap_ids": len(pair_swap_ids),
            "mapped_swap_ids": len(mapped_swap_ids),
            "excluded_swap_ids": len(excluded),
        },
        "summary": summary,
        "events": rows,
        "months": months_report,
        "excluded": excluded,
        "alias_count": alias_count,
    }

    out.mkdir(parents=True)
    np.save(out / "controls.npy", controls, allow_pickle=False)
    with open(out / "report.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, sort_keys=True, allow_nan=False, indent=2, default=_json_default)
        fh.write("\n")


if __name__ == "__main__":
    main()
