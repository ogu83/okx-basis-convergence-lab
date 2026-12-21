import numpy as np


def eligible(a, start):
    n = a.shape[0]
    mask = np.zeros(n, dtype=bool)
    if n == 0:
        return mask

    # Quote turnover with NaN treated as zero.
    vol = np.where(np.isnan(a[:, 3]), 0.0, a[:, 3])

    # A bar is structurally valid when uniquely mapped and both closes exist.
    valid = (a[:, 8] == 1.0)
    valid &= (a[:, 0] > 0) & (a[:, 4] > 0)

    pref_valid = np.zeros(n + 1, dtype=np.int64)
    np.cumsum(valid.astype(np.int64), out=pref_valid[1:])

    pref_vol = np.zeros(n + 1, dtype=np.float64)
    np.cumsum(vol, out=pref_vol[1:])

    idx = np.arange(n)
    idx0 = np.maximum(0, idx - 1439)
    idx60 = np.maximum(0, idx - 59)

    trail_count = pref_valid[idx + 1] - pref_valid[idx0]
    trail_vol = pref_vol[idx + 1] - pref_vol[idx0]
    last60_vol = pref_vol[idx + 1] - pref_vol[idx60]

    cur_vol = a[:, 3] >= 1000.0
    cur_con = a[:, 7] > 0.0

    prev_vol = np.zeros(n, dtype=bool)
    prev_con = np.zeros(n, dtype=bool)
    if n > 1:
        prev_vol[1:] = cur_vol[:-1]
        prev_con[1:] = cur_con[:-1]

    t = start + idx + 1
    tmod = np.mod(t, 480)
    calendar_ok = (tmod >= 5) & (tmod <= 440)
    future_ok = (idx + 36) < n

    mask = (
        (idx >= 1439)
        & (trail_count == 1440)
        & (trail_vol >= 1_000_000.0)
        & (last60_vol >= 25_000.0)
        & cur_vol
        & prev_vol
        & cur_con
        & prev_con
        & calendar_ok
        & future_ok
    )
    return mask


def signals(a, mask):
    premium = (a[:, 0] > 0) & (a[:, 4] >= 1.015 * a[:, 0])
    candidates = np.flatnonzero(mask[1:] & premium[1:] & premium[:-1]) + 1
    out = []
    for i in candidates:
        if not out or i - out[-1] >= 60:
            out.append(int(i))
    return out


def _premium(a, j):
    n = a.shape[0]
    if j < 0 or j >= n:
        return None
    s = a[j, 0]
    p = a[j, 4]
    if np.isnan(s) or np.isnan(p) or s <= 0 or p <= 0:
        return None
    return float(p / s - 1.0)


def _slip_rate(price, high, low):
    if np.isnan(high) or np.isnan(low):
        spread = 0.0
    else:
        spread = max(0.0, float(high) - float(low))
    return max(0.001, 0.10 * spread / float(price))


def trade(a, start, i, ft, fr):
    n = a.shape[0]
    sig_prem = _premium(a, i)

    e = i + 1

    entry_ok = False
    if 0 <= e < n:
        s_e = a[e, 0]
        p_e = a[e, 4]
        entry_ok = (
            (not np.isnan(s_e)) and float(s_e) > 0
            and (not np.isnan(p_e)) and float(p_e) > 0
            and (not np.isnan(a[e, 3])) and float(a[e, 3]) >= 1000.0
            and (not np.isnan(a[e, 7])) and float(a[e, 7]) > 0.0
        )

    ent_prem = _premium(a, e)

    if not entry_ok:
        return {
            'status': 'miss', 'reason': 'entry', 'x': None,
            'gross': 0.0, 'fees': 0.0, 'slip': 0.0, 'floor_net': 0.0,
            'funding': 0.0, 'net': 0.0,
            'signal_premium': sig_prem, 'entry_premium': ent_prem,
            'exit_premium': None,
        }

    s_e = float(a[e, 0])
    p_e = float(a[e, 4])
    d = s_e + p_e
    ent_prem = float(p_e / s_e - 1.0)

    x = None
    for j in range(i + 31, i + 37):
        if j < 0 or j >= n:
            continue
        s_j = a[j, 0]
        p_j = a[j, 4]
        if (
            (not np.isnan(s_j)) and float(s_j) > 0
            and (not np.isnan(p_j)) and float(p_j) > 0
            and (not np.isnan(a[j, 3])) and float(a[j, 3]) >= 1000.0
            and (not np.isnan(a[j, 7])) and float(a[j, 7]) > 0.0
        ):
            x = j
            break

    if x is None:
        return {
            'status': 'stress', 'reason': 'exit', 'x': None,
            'gross': 0.0, 'fees': 0.0, 'slip': 0.0, 'floor_net': -1.0,
            'funding': 0.0, 'net': -1.0,
            'signal_premium': sig_prem, 'entry_premium': ent_prem,
            'exit_premium': None,
        }

    stress_reason = None
    for j in range(i + 2, x + 1):
        if j >= n:
            break
        if np.isnan(a[j, 0]) or np.isnan(a[j, 4]):
            stress_reason = 'gap'
            break
        if (not np.isnan(a[j, 5])) and float(a[j, 5]) >= 1.99 * p_e:
            stress_reason = 'liquidation'
            break

    if stress_reason is not None:
        return {
            'status': 'stress', 'reason': stress_reason, 'x': x,
            'gross': 0.0, 'fees': 0.0, 'slip': 0.0, 'floor_net': -1.0,
            'funding': 0.0, 'net': -1.0,
            'signal_premium': sig_prem, 'entry_premium': ent_prem,
            'exit_premium': _premium(a, x),
        }

    s_x = float(a[x, 0])
    p_x = float(a[x, 4])
    exit_prem = float(p_x / s_x - 1.0)

    gross = ((p_e - s_e) - (p_x - s_x)) / d

    fee_s = 0.001
    fee_p = 0.0005
    fees = (s_e * fee_s + p_e * fee_p + s_x * fee_s + p_x * fee_p) / d

    slip_s_e = _slip_rate(s_e, a[e, 1], a[e, 2])
    slip_p_e = _slip_rate(p_e, a[e, 5], a[e, 6])
    slip_s_x = _slip_rate(s_x, a[x, 1], a[x, 2])
    slip_p_x = _slip_rate(p_x, a[x, 5], a[x, 6])
    slip = (s_e * slip_s_e + p_e * slip_p_e + s_x * slip_s_x + p_x * slip_p_x) / d

    floor_slip = (s_e + p_e + s_x + p_x) * 0.001 / d

    e_ms = (start + e + 1) * 60000
    x_ms = (start + x + 1) * 60000

    ft_arr = np.asarray(ft, dtype=np.int64)
    funding_sum = 0.0
    if ft_arr.size:
        lo = int(np.searchsorted(ft_arr, e_ms, side='right'))
        hi = int(np.searchsorted(ft_arr, x_ms, side='right'))
        for k in range(lo, hi):
            ts = int(ft_arr[k])
            bidx = (ts // 60000) - start - 1
            if 0 <= bidx < n:
                p_last = a[bidx, 4]
                if (not np.isnan(p_last)) and float(p_last) > 0:
                    funding_sum += float(fr[k]) * float(p_last)

    funding = funding_sum / d

    net = gross + funding - fees - slip
    floor_net = gross + funding - fees - floor_slip

    return {
        'status': 'ok', 'reason': '', 'x': x,
        'gross': float(gross), 'fees': float(fees), 'slip': float(slip),
        'floor_net': float(floor_net), 'funding': float(funding), 'net': float(net),
        'signal_premium': sig_prem, 'entry_premium': ent_prem,
        'exit_premium': exit_prem,
    }
