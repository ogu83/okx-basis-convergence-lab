import sys, os, json
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
from data import metadata, panels

from archive import MONTHS

TOL = 1e-11
STOL = 1e-9
AC = [0]

def chk(cond, msg=''):
    assert cond, msg
    AC[0] += 1

base = sys.argv[1]
with open(os.path.join(base, 'report.json')) as f:
    report = json.load(f)
summary, events = report['summary'], report['events']
N = len(events)
C = np.load(os.path.join(base, 'controls.npy'))
chk(C.shape == (N, 1000), 'controls shape')
split_min = int(datetime(2022, 10, 15, tzinfo=timezone.utc).timestamp() // 60)

def assess(a, off, start, ft, fr):
    e = off + 1
    S_e, P_e = float(a[e, 0]), float(a[e, 4])
    if not (np.isfinite(S_e) and np.isfinite(P_e) and S_e > 0 and P_e > 0
            and float(a[e, 3]) >= 1000 and float(a[e, 7]) > 0):
        return 'miss', None, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    D = S_e + P_e
    ss_e = max(0.001, 0.10 * (float(a[e, 1]) - float(a[e, 2])) / S_e)
    ps_e = max(0.001, 0.10 * (float(a[e, 5]) - float(a[e, 6])) / P_e)
    fees = (S_e * 0.001 + P_e * 0.0005) / D
    slip = (S_e * ss_e + P_e * ps_e) / D
    floor_slip = (S_e + P_e) * 0.001 / D
    x = None
    for j in range(off + 31, min(off + 37, a.shape[0])):
        if (np.isfinite(a[j, 0]) and np.isfinite(a[j, 4]) and a[j, 0] > 0 and a[j, 4] > 0
                and float(a[j, 3]) >= 1000 and float(a[j, 7]) > 0):
            x = j
            break
    if x is None:
        return 'stress', None, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0
    for j in range(off + 2, x + 1):
        if (not (np.isfinite(a[j, 0]) and np.isfinite(a[j, 4]) and a[j, 0] > 0 and a[j, 4] > 0)
                or float(a[j, 5]) >= 1.99 * P_e):
            return 'stress', None, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0
    S_x, P_x = float(a[x, 0]), float(a[x, 4])
    ss_x = max(0.001, 0.10 * (float(a[x, 1]) - float(a[x, 2])) / S_x)
    ps_x = max(0.001, 0.10 * (float(a[x, 5]) - float(a[x, 6])) / P_x)
    fees += (S_x * 0.001 + P_x * 0.0005) / D
    slip += (S_x * ss_x + P_x * ps_x) / D
    floor_slip += (S_x + P_x) * 0.001 / D
    quantity = 100 / S_e
    spot_pnl = (S_x-S_e)*quantity
    perp_pnl = (P_e-P_x)*quantity
    gross = (spot_pnl + perp_pnl)/(100 + P_e*quantity)
    funding = 0.0
    lo, hi = (start + e + 1) * 60000, (start + x + 1) * 60000
    for k in range(len(ft)):
        ts = int(ft[k])
        if lo < ts <= hi:
            jj = ts // 60000 - start - 1
            if 0 <= jj < a.shape[0] and np.isfinite(a[jj, 4]):
                funding += float(fr[k]) * float(a[jj, 4])
    funding /= D
    return 'ok', x, gross + funding - fees - slip, gross, slip, fees, funding, gross + funding - fees - floor_slip

t_arr = np.array([ev['t'] for ev in events], dtype=np.int64)
statuses = [None] * N
nets = [0.0] * N
xs = [None] * N
grosses = [0.0] * N
slips = [0.0] * N
feesv = [0.0] * N
fundsv = [0.0] * N
floors = [0.0] * N

if N:
    pairs, mapping, meta_ev = metadata()
    by_month = defaultdict(list)
    for k, ev in enumerate(events):
        by_month[datetime.utcfromtimestamp(ev['t'] * 60).strftime('%Y-%m')].append((k, ev))
    for month in MONTHS:
        if month not in by_month:
            continue
        wanted = {ev['swap'] for _,ev in by_month[month]}
        pl = list(panels(month, pairs[pairs.swap_id.isin(wanted)], mapping, meta_ev))
        last = {}
        for k, ev in by_month[month]:
            found = None
            for sw, sp, start, a, ft, fr in pl:
                if str(sw) == str(ev['swap']) and str(sp) == str(ev['spot']):
                    off = ev['t'] - start - 1
                    if 0 <= off < a.shape[0]:
                        found = (off, start, a, ft, fr)
                        break
            chk(found is not None, 'panel found')
            off, start, a, ft, fr = found
            chk(off >= 1439, 'warmup')
            chk(off - last.get(ev['swap'], -60) >= 60, 'cooldown')
            last[ev['swap']] = off
            w = a[off - 1439:off + 1]
            chk(bool(np.all(np.isfinite(w[:, 0]))) and bool(np.all(np.isfinite(w[:, 4]))), 'exist')
            chk(bool(np.all(w[:, 8] == 1)), 'mapping')
            chk(float(np.sum(w[:, 3])) >= 1e6, 'turnover1440')
            chk(float(np.sum(a[off - 59:off + 1, 3])) >= 25000, 'turnover60')
            chk(float(a[off - 1, 3]) >= 1000 and float(a[off, 3]) >= 1000, 'turnover bars')
            chk(float(a[off - 1, 7]) > 0 and float(a[off, 7]) > 0, 'contracts')
            chk(float(a[off - 1, 0]) > 0 and float(a[off - 1, 4]) > 0 and float(a[off, 0]) > 0 and float(a[off, 4]) > 0, 'closes')
            chk(float(a[off - 1, 4]) >= 1.015 * float(a[off - 1, 0]), 'prem i-1')
            chk(float(a[off, 4]) >= 1.015 * float(a[off, 0]), 'prem i')
            chk(5 <= (ev['t'] % 480) <= 440, 'settle window')
            chk(off + 36 < a.shape[0], 'exit room')
            statuses[k], xs[k], nets[k], grosses[k], slips[k], feesv[k], fundsv[k], floors[k] = assess(a, off, start, ft, fr)

for k, ev in enumerate(events):
    chk(ev['status'] == statuses[k], 'status')
    if statuses[k] in ('miss', 'stress'):
        chk(abs(ev['net'] - nets[k]) <= TOL, 'net unfilled/stress')
    else:
        chk(ev['x'] == xs[k], 'x')
        chk(abs(ev['net'] - nets[k]) <= TOL, 'net')
        chk(abs(ev['gross'] - grosses[k]) <= TOL, 'gross')
        chk(abs(ev['slip'] - slips[k]) <= TOL, 'slip')
        chk(abs(ev['fees'] - feesv[k]) <= TOL, 'fees')
        chk(abs(ev['funding'] - fundsv[k]) <= TOL, 'funding')
        chk(abs(ev['floor_net'] - floors[k]) <= TOL, 'floor_net')

net_arr = np.array(nets, dtype=np.float64)
attempts, filled = N, int(np.sum([s != 'miss' for s in statuses]))
days = int(np.unique(t_arr // 1440).size)

matched = ~np.isnan(C).all(axis=1)
if matched.any():
    matched_mean = float(np.mean(net_arr[matched]))
    beaten = int(np.sum(np.nanmean(C[matched], axis=0) < matched_mean))
else:
    matched_mean = None
    beaten = None

first = net_arr[t_arr < split_min]
second = net_arr[t_arr >= split_min]
first_mean = float(np.mean(first)) if first.size else None
second_mean = float(np.mean(second)) if second.size else None

Ddays = int(np.unique(t_arr // 1440).size)
if Ddays:
    dates = np.unique(t_arr // 1440)
    day = t_arr // 1440
    dsum = np.array([net_arr[day == d].sum() for d in dates])
    dcnt = np.array([np.sum(day == d) for d in dates])
    idx = np.random.default_rng(2026122105).integers(0, Ddays, size=(10000, Ddays))
    boot = dsum[idx].sum(axis=1) / dcnt[idx].sum(axis=1)
    lower = float(np.percentile(boot, 2.5))
else:
    lower = None

chk(summary['attempts'] == attempts, 'summary attempts')
chk(summary['filled'] == filled, 'summary filled')
chk(summary['days'] == days, 'summary days')
chk(summary['net'] is None if not N else abs(summary['net'] - float(np.mean(net_arr))) <= TOL, 'summary net')
chk(summary['beaten'] == beaten, 'summary beaten')
chk(summary['lower'] is None if lower is None else abs(summary['lower'] - lower) <= STOL, 'summary lower')
chk(summary['first_mean'] is None if first_mean is None else abs(summary['first_mean'] - first_mean) <= TOL, 'summary first')
chk(summary['second_mean'] is None if second_mean is None else abs(summary['second_mean'] - second_mean) <= TOL, 'summary second')
chk(int(matched.sum()) == summary['matched'], 'number of matched events')
if N:
    from collections import Counter
    concentration = max(Counter(row['swap'] for row in events).values()) / N
    chk(abs(summary['max_share']-concentration)<TOL,'concentration')
    passed = (filled>=200 and filled >= 0.90*N and days>=40 and 'stress' not in statuses
              and first_mean is not None and second_mean is not None
              and min(first_mean,second_mean,lower,float(net_arr.mean()))>0
              and matched.sum()>=0.90*N and beaten>=951 and concentration<=0.25)
    chk(summary["verdict"] == ("PASS" if passed else "FAIL"),"gates")
else:
    chk(summary['verdict']=='FAIL','empty sample')
print(f'audit ok: {AC[0]} assertions')
