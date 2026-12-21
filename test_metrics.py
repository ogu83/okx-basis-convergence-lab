import numpy as np
from datetime import datetime, timedelta, timezone

from metrics import evaluate


def _row(t, swap, spot, status="ok", net=0.01):
    return {
        "t": t,
        "swap": swap,
        "spot": spot,
        "status": status,
        "reason": "" if status == "ok" else ("entry" if status == "miss" else "gap"),
        "x": 31 if status == "ok" else None,
        "gross": 0.02,
        "fees": 0.004,
        "slip": 0.004,
        "floor_net": 0.01,
        "funding": 0.002,
        "net": net,
        "signal_premium": 0.006,
        "entry_premium": 0.005,
        "exit_premium": 0.003,
    }


def test_pass_criteria():
    names = ["AAA", "BBB", "CCC", "DDD", "EEE"]
    start = datetime(2022, 6, 1, 9, 0, 0, tzinfo=timezone.utc)

    rows = []
    draws = []
    for k in range(50):
        day = start + timedelta(days=7 * k)
        t = int(day.timestamp() // 60)
        for name in names:
            rows.append(_row(t, name, name + ":SPOT"))
            draws.append(np.zeros(1000))

    res = evaluate(rows, draws)

    assert res["verdict"] == "PASS"
    assert res["failed"] == []
    assert res["attempts"] == 250
    assert res["filled"] == 250
    assert res["misses"] == 0
    assert res["stress"] == 0
    assert res["days"] == 50
    assert res["matched"] == 250
    assert res["beaten"] == 1000
    assert abs(res["net"] - 0.01) < 1e-12
    assert abs(res["lower"] - 0.01) < 1e-12
    assert abs(res["first_mean"] - 0.01) < 1e-12
    assert abs(res["second_mean"] - 0.01) < 1e-12
    assert abs(res["matched_mean"] - 0.01) < 1e-12
    assert abs(res["random_median"] - 0.0) < 1e-12
    assert abs(res["max_share"] - 0.2) < 1e-12
    assert res["top_swap"] in names


def test_strict_tie_is_not_a_beat():
    start = datetime(2022, 6, 1, 9, 0, 0, tzinfo=timezone.utc)
    t = int(start.timestamp() // 60)

    r1 = _row(t, "AAA", "AAA:SPOT")
    r2 = _row(t + 60, "BBB", "BBB:SPOT")

    d1 = np.zeros(1000)
    d1[0] = 0.01
    d2 = np.zeros(1000)
    d2[0] = 0.01

    res = evaluate([r1, r2], [d1, d2])

    # The strict comparison means an exactly equal schedule is not beaten.
    assert res["beaten"] == 999
    assert abs(res["matched_mean"] - 0.01) < 1e-12


def test_empty_returns_fail_no_throw():
    res = evaluate([], [])

    assert res["verdict"] == "FAIL"
    assert res["attempts"] == 0
    assert res["filled"] == 0
    assert res["misses"] == 0
    assert res["stress"] == 0
    assert res["days"] == 0
    assert res["matched"] == 0
    assert res["beaten"] is None
    assert res["net"] is None
    assert res["lower"] is None
    assert res["first_mean"] is None
    assert res["second_mean"] is None
    assert res["matched_mean"] is None
    assert res["random_median"] is None
    assert isinstance(res["failed"], list) and len(res["failed"]) > 0


def test_unmatched_reports_null_for_comparison():
    start = datetime(2022, 6, 1, 9, 0, 0, tzinfo=timezone.utc)
    t = int(start.timestamp() // 60)

    r1 = _row(t, "AAA", "AAA:SPOT")
    r2 = _row(t + 60, "BBB", "BBB:SPOT")

    res = evaluate([r1, r2], [None, None])

    assert res["matched"] == 0
    assert res["matched_mean"] is None
    assert res["random_median"] is None
    assert res["beaten"] is None
    assert res["verdict"] == "FAIL"
