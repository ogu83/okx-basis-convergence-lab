import pandas as pd
import numpy as np
import pyarrow.parquet as pq
from archive import SNAPSHOT, MONTHS, identities, verify, check_times


def metadata():
    verify()
    pairs = pd.read_parquet(SNAPSHOT / 'spot_pair.parquet')
    check_times(pairs.end.to_numpy() - 1)
    roster = pd.read_parquet(SNAPSHOT / 'roster.parquet')
    check_times(roster.last_open_time.to_numpy())
    fund = pd.read_parquet(SNAPSHOT / 'funding.parquet').sort_values('funding_time')
    check_times(fund.funding_time.to_numpy())
    events = {
        inst: (g.funding_time.to_numpy(), g.funding_rate.to_numpy())
        for inst, g in fund.groupby('inst_id')
    }
    for _, rates in events.values():
        if not np.all(np.isfinite(rates)):
            raise ValueError('non-finite funding rate')
    mapping = identities(roster[roster['product'] == 'swap_candles'], events)
    return pairs, mapping, events


def _read(kind, ids, month, lo, n):
    vol = 'quote_volume' if kind == 'spot' else 'contracts'
    cols = ['inst_id', 'open_time', 'close', 'high', 'low', vol]
    grids = {s: np.full((n, 4), np.nan) for s in ids}
    with pq.ParquetFile(SNAPSHOT / f'{kind}_candles/month={month}/part.parquet') as parquet:
        for i in range(parquet.num_row_groups):
            table = parquet.read_row_group(i, columns=cols)
            labels = table['inst_id'].combine_chunks().dictionary_encode()
            if hasattr(labels, 'chunk'):
                labels = labels.chunk(0)
            names = labels.dictionary.to_pylist()
            codes = labels.indices.to_numpy()
            ts = np.asarray(table['open_time'].to_numpy(), dtype=np.int64)
            check_times(ts)
            if np.any(ts % 60000):
                raise ValueError("unaligned minute")
            pos = ts // 60000 - lo
            if pos.min() < 0 or pos.max() >= n:
                raise ValueError('position out of range')
            values = [table[c].to_numpy() for c in cols[2:]]
            boundaries = np.r_[0, np.flatnonzero(codes[1:] != codes[:-1]) + 1, len(codes)]
            for l, r in zip(boundaries[:-1], boundaries[1:]):
                name = names[codes[l]]
                if name not in grids:
                    continue
                seg = pos[l:r]
                if np.any(np.diff(seg) <= 0):
                    raise ValueError('positions not strictly increasing')
                if np.any(np.isfinite(grids[name][seg])):
                    raise ValueError('positions already used')
                for j in range(4):
                    grids[name][seg, j] = values[j][l:r]
    return grids


def panels(month, pairs, mapping, events):
    if month not in MONTHS:
        raise ValueError('invalid month')
    start = pd.Timestamp(month + '-01', tz='UTC')
    until = start + pd.offsets.MonthBegin(1)
    until = min(until, pd.Timestamp('2023-05-31 16:00', tz='UTC'))
    lo = int(start.timestamp() // 60)
    end_min = int(until.timestamp() // 60)
    n = end_min - lo
    lo_ms = lo * 60000
    end_ms = end_min * 60000
    sel = pairs[
        (pairs.start < end_ms) &
        (pairs.end > lo_ms) &
        pairs.swap_id.isin(mapping.keys())
    ].copy()
    spot = _read('spot', sorted(sel.spot_id.unique()), month, lo, n)
    swap = _read('swap', sorted(sel.swap_id.unique()), month, lo, n)
    for (swap_id, spot_id), group in sel.groupby(['swap_id', 'spot_id'], sort=True):
        a = np.full((n, 9), np.nan)
        a[:, 0:4] = spot[spot_id]
        a[:, 4:8] = swap[swap_id]
        a[:, 8] = 0
        for row in group.itertuples(index=False):
            s = max(0, int(row.start // 60000) - lo)
            e = min(n, int(row.end // 60000) - lo)
            if e > s:
                a[s:e, 8] = 1
        ft, fr = events[mapping[swap_id]]
        yield swap_id, spot_id, lo, a, ft, fr
