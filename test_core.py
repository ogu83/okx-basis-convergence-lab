import numpy as np
from core import eligible, signals, trade


def mk(n, s=1.0, p=1.0, turn=10000.0, ct=1000.0, flag=1.0):
    a = np.zeros((n, 9))
    a[:, 0] = a[:, 1] = a[:, 2] = s
    a[:, 3] = turn
    a[:, 4] = a[:, 5] = a[:, 6] = p
    a[:, 7] = ct
    a[:, 8] = flag
    return a


def test_eligible_timing_lookback_mapping_end_partition():
    n = 2000
    a = mk(n, turn=10000.0, ct=1000.0)
    T = np.arange(n) + 1
    exp = (np.arange(n) >= 1439) & (T % 480 >= 5) & (T % 480 <= 440) & (np.arange(n) + 36 < n)
    m = eligible(a, 0)
    assert np.array_equal(m, exp)
    assert m[1500] and 1501 % 480 == 61
    assert not m[1400]
    assert not m[n - 1]
    b = a.copy()
    b[100, 8] = 0.0
    assert not eligible(b, 0)[1500]


def test_signals_consecutive_qualifying_and_cooldown():
    n = 200
    a = mk(n, s=1.0, p=1.02, turn=1000000.0, ct=1.0)
    mask = np.ones(n, dtype=bool)
    out = signals(a, mask)
    assert out[0] == 1
    assert 2 not in out
    assert 61 in out
    assert all(out[k + 1] - out[k] >= 60 for k in range(len(out) - 1))


def test_trade_exact_numerator_fees_slippage_floors():
    i = 5
    n = i + 37
    a = mk(n, s=100.0, p=102.0, turn=2000.0, ct=10.0)
    x = i + 31
    a[x, 0] = a[x, 1] = a[x, 2] = 110.0
    a[x, 4] = a[x, 5] = a[x, 6] = 110.0
    q = 100.0 / 100.0
    d = 202.0
    fee = (0.001 * 100 + 0.0005 * 102 + 0.001 * 110 + 0.0005 * 110) * q
    slip = (0.001 * 100 + 0.001 * 102 + 0.001 * 110 + 0.001 * 110) * q
    r = trade(a, 0, i, np.array([]), np.array([]))
    assert r['status'] == 'ok' and r['x'] == x
    assert abs(r['gross'] - 2.0 / d) < 1e-12
    assert abs(r['fees'] - fee / d) < 1e-12
    assert abs(r['slip'] - slip / d) < 1e-12
    assert r['funding'] == 0.0
    assert abs(r['net'] - (2.0 - fee - slip) / d) < 1e-12
    assert abs(r['floor_net'] - r['net']) < 1e-12
    assert abs(r['signal_premium'] - 0.02) < 1e-12
    assert abs(r['entry_premium'] - 0.02) < 1e-12
    assert abs(r['exit_premium']) < 1e-12


def test_trade_asymmetric_slippage_and_floor_net():
    i = 5
    n = i + 37
    a = mk(n, s=100.0, p=102.0, turn=2000.0, ct=10.0)
    e = i + 1
    x = i + 31
    a[x, 0] = 110.0
    a[x, 4] = 110.0
    a[e, 1] = 110.0; a[e, 2] = 90.0
    a[e, 5] = 104.0; a[e, 6] = 100.0
    a[x, 1] = 115.0; a[x, 2] = 105.0
    a[x, 5] = 120.0; a[x, 6] = 100.0
    q = 1.0
    d = 202.0
    prices = [100.0, 102.0, 110.0, 110.0]
    rates = [max(0.001, 0.10 * (110.0 - 90.0) / 100.0),
             max(0.001, 0.10 * (104.0 - 100.0) / 102.0),
             max(0.001, 0.10 * (115.0 - 105.0) / 110.0),
             max(0.001, 0.10 * (120.0 - 100.0) / 110.0)]
    slip = sum(r * pr * q for r, pr in zip(rates, prices))
    fee = (0.001 * 100 + 0.0005 * 102 + 0.001 * 110 + 0.0005 * 110) * q
    floor_slip = (0.001 * 100 + 0.001 * 102 + 0.001 * 110 + 0.001 * 110) * q
    r = trade(a, 0, i, np.array([]), np.array([]))
    assert abs(r['slip'] - slip / d) < 1e-12
    assert abs(r['net'] - (2.0 - fee - slip) / d) < 1e-12
    assert abs(r['floor_net'] - (2.0 - fee - floor_slip) / d) < 1e-12


def test_trade_funding_boundary_and_delayed_exit():
    i = 5
    n = i + 37
    a = mk(n, s=100.0, p=102.0, turn=2000.0, ct=10.0)
    x = i + 31
    a[x, 0] = 110.0; a[x, 4] = 110.0
    d = 202.0
    r = trade(a, 0, i, np.array([420000, 420001, 2220000]), np.array([0.001, 0.001, 0.001]))
    assert r['x'] == x
    assert abs(r['funding'] - (0.001 * 102 + 0.001 * 110) / d) < 1e-12
    b = a.copy()
    b[x:x + 4, 3] = 500.0
    b[i + 35, 0] = 110.0; b[i + 35, 4] = 110.0
    r = trade(b, 0, i, np.array([420001, 2460000, 2460001]), np.array([0.001, 0.001, 0.001]))
    assert r['x'] == i + 35
    assert abs(r['funding'] - (0.001 * 102 + 0.001 * 110) / d) < 1e-12


def test_trade_miss_gap_liquidation_absent_exit():
    i = 5
    n = i + 37
    a = mk(n, s=100.0, p=102.0, turn=2000.0, ct=10.0)
    e = i + 1
    x = i + 31
    a[x, 0] = 110.0; a[x, 4] = 110.0
    m = a.copy(); m[e, 3] = 500.0
    r = trade(m, 0, i, np.array([]), np.array([]))
    assert r['status'] == 'miss' and r['reason'] == 'entry'
    assert (r['gross'], r['fees'], r['slip'], r['funding'], r['net']) == (0.0, 0.0, 0.0, 0.0, 0.0)
    g = a.copy(); g[20, 0] = np.nan
    r = trade(g, 0, i, np.array([]), np.array([]))
    assert r['status'] == 'stress' and r['reason'] == 'gap'
    assert r['net'] == -1.0 and r['floor_net'] == -1.0 and r['gross'] == 0.0
    lq = a.copy(); lq[20, 5] = 1.99 * 102.0
    r = trade(lq, 0, i, np.array([]), np.array([]))
    assert r['status'] == 'stress' and r['reason'] == 'liquidation'
    assert r['net'] == -1.0 and r['floor_net'] == -1.0
    ab = a.copy(); ab[x:x + 6, 3] = 500.0
    r = trade(ab, 0, i, np.array([]), np.array([]))
    assert r['status'] == 'stress' and r['reason'] == 'exit'
    assert r['net'] == -1.0 and r['floor_net'] == -1.0

def test_past_and_future_separation():
    a = mk(2000, s=100., p=102.)
    assert eligible(a,0)[1500]
    a[1501:,:] = np.nan
    assert eligible(a,0)[1500]
    a[1499,0] = 0.
    assert not eligible(a,0)[1500]


def test_threshold_and_volume_edges():
    a = mk(2000, s=100., p=101.5)
    m = np.zeros(len(a), dtype=bool)
    m[1500] = True
    assert signals(a,m) == [1500]
    a[1499,4] = 101.49
    assert signals(a,m) == []
    a[1500,3] = 999.
    assert not eligible(a,0)[1500]
