import math
from collections import OrderedDict
from datetime import datetime, timezone

import numpy as np

_CUTOFF_MIN = int(datetime(2022, 10, 15, 0, 0, tzinfo=timezone.utc).timestamp() // 60)
_BOOT_DRAWS = 10000
_BOOT_SEED = 2026122105
_CONTROL_DRAWS = 1000


def _num(v):
    """Return a finite Python float or None."""
    if v is None:
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(x) or math.isinf(x):
        return None
    return x


def _zero(v):
    """Return 0.0 for missing/non-finite values, else the finite float."""
    x = _num(v)
    return 0.0 if x is None else x


def _u(x):
    """JSON-safe scalar: native float or None."""
    return None if x is None else float(x)


def _utc_date(epoch_min):
    return datetime.fromtimestamp(int(epoch_min) * 60, tz=timezone.utc).date()


def evaluate(rows, draws):
    """Aggregate pre-drawn events into the SPEC.md gate report."""

    if len(rows) == 0:
        return OrderedDict([
            ("attempts", 0),
            ("filled", 0),
            ("misses", 0),
            ("stress", 0),
            ("days", 0),
            ("matched", 0),
            ("beaten", None),
            ("lower", None),
            ("first_mean", None),
            ("second_mean", None),
            ("max_share", None),
            ("top_swap", None),
            ("gross", None),
            ("fees", None),
            ("slip", None),
            ("funding", None),
            ("net", None),
            ("floor_net", None),
            ("matched_mean", None),
            ("random_median", None),
            ("signal_premium", None),
            ("entry_premium", None),
            ("exit_premium", None),
            ("failed", ["filled", "days", "fill_rate", "net_mean", "period_mean",
                        "bootstrap", "coverage", "beaten", "concentration"]),
            ("verdict", "FAIL"),
        ])

    n = len(rows)

    filled = 0
    misses = 0
    stress = 0

    nets = []
    gross_sum = 0.0
    fees_sum = 0.0
    slip_sum = 0.0
    funding_sum = 0.0
    floor_sum = 0.0

    prem_sig_sum = 0.0
    prem_sig_n = 0
    prem_ent_sum = 0.0
    prem_ent_n = 0
    prem_exit_sum = 0.0
    prem_exit_n = 0

    first_sum = 0.0
    first_n = 0
    second_sum = 0.0
    second_n = 0

    swap_counts = {}
    date_sums = {}
    date_counts = {}

    for i, row in enumerate(rows):
        status = row.get("status")
        if status == "stress":
            stress += 1
            filled += 1
        elif status == "ok":
            filled += 1
        else:
            # Primary status set from core.py: 'miss', 'stress', 'ok'.
            misses += 1

        net_value = _zero(row.get("net"))
        nets.append(net_value)

        gross_sum += _zero(row.get("gross"))
        fees_sum += _zero(row.get("fees"))
        slip_sum += _zero(row.get("slip"))
        funding_sum += _zero(row.get("funding"))
        floor_sum += _zero(row.get("floor_net"))

        if status == "ok":
            sp = _num(row.get("signal_premium"))
            if sp is not None:
                prem_sig_sum += sp
                prem_sig_n += 1
            ep = _num(row.get("entry_premium"))
            if ep is not None:
                prem_ent_sum += ep
                prem_ent_n += 1
            xp = _num(row.get("exit_premium"))
            if xp is not None:
                prem_exit_sum += xp
                prem_exit_n += 1

        tmin = int(row.get("t", 0))
        if tmin < _CUTOFF_MIN:
            first_sum += net_value
            first_n += 1
        else:
            second_sum += net_value
            second_n += 1

        swap = row.get("swap")
        if swap is not None:
            swap_counts[swap] = swap_counts.get(swap, 0) + 1

        day = _utc_date(tmin)
        date_sums[day] = date_sums.get(day, 0.0) + net_value
        date_counts[day] = date_counts.get(day, 0) + 1

    net_mean = sum(nets) / n
    gross_mean = gross_sum / n
    fees_mean = fees_sum / n
    slip_mean = slip_sum / n
    funding_mean = funding_sum / n
    floor_mean = floor_sum / n

    first_mean = (first_sum / first_n) if first_n else None
    second_mean = (second_sum / second_n) if second_n else None

    signal_premium_mean = (prem_sig_sum / prem_sig_n) if prem_sig_n else None
    entry_premium_mean = (prem_ent_sum / prem_ent_n) if prem_ent_n else None
    exit_premium_mean = (prem_exit_sum / prem_exit_n) if prem_exit_n else None

    # Matched comparison uses the pre-drawn random schedules only.
    matched_idx = [i for i, d in enumerate(draws) if d is not None]
    matched_count = len(matched_idx)

    if matched_count > 0:
        matched_net_vals = np.array([nets[i] for i in matched_idx], dtype=float)
        matched_mean = float(np.mean(matched_net_vals))

        stacked = [np.asarray(draws[i], dtype=float) for i in matched_idx]
        matrix = np.stack(stacked)  # shape (matched_count, 1000)
        schedule_means = np.mean(matrix, axis=0)  # one mean per control schedule
        random_median = float(np.median(schedule_means))
        beaten = int(np.count_nonzero(matched_mean > schedule_means))
    else:
        matched_mean = None
        random_median = None
        beaten = None

    # Date-cluster bootstrap over sorted distinct UTC signal dates.
    dates = sorted(date_sums.keys())
    days = len(dates)
    lower = None
    if days > 0:
        date_sums_arr = np.array([date_sums[d] for d in dates], dtype=float)
        date_counts_arr = np.array([date_counts[d] for d in dates], dtype=np.int64)

        rng = np.random.default_rng(_BOOT_SEED)
        idx = rng.integers(0, days, size=(_BOOT_DRAWS, days))

        total_counts = date_counts_arr[idx].sum(axis=1).astype(float)
        total_sums = date_sums_arr[idx].sum(axis=1)
        resampled_means = total_sums / total_counts
        lower = float(np.percentile(resampled_means, 2.5, method="linear"))

    max_count = max(swap_counts.values()) if swap_counts else 0
    max_share = (max_count / n) if n else None
    top_swap = (max(swap_counts, key=swap_counts.get) if swap_counts else None)

    fill_rate = (filled / n) if n else None
    coverage = (matched_count / n) if n else None

    failed = []
    if filled < 200:
        failed.append("filled")
    if days < 40:
        failed.append("days")
    if fill_rate is None or fill_rate < 0.90:
        failed.append("fill_rate")
    if stress != 0:
        failed.append("stress")
    if net_mean is None or not net_mean > 0:
        failed.append("net_mean")
    if (first_mean is None or second_mean is None
            or not first_mean > 0 or not second_mean > 0):
        failed.append("period_mean")
    if lower is None or not lower > 0:
        failed.append("bootstrap")
    if coverage is None or coverage < 0.90:
        failed.append("coverage")
    if beaten is None or beaten < 951:
        failed.append("beaten")
    if max_share is None or max_share > 0.25:
        failed.append("concentration")

    verdict = "PASS" if not failed else "FAIL"

    return OrderedDict([
        ("attempts", n),
        ("filled", filled),
        ("misses", misses),
        ("stress", stress),
        ("days", days),
        ("matched", matched_count),
        ("beaten", beaten),
        ("lower", _u(lower)),
        ("first_mean", _u(first_mean)),
        ("second_mean", _u(second_mean)),
        ("max_share", _u(max_share)),
        ("top_swap", top_swap),
        ("gross", _u(gross_mean)),
        ("fees", _u(fees_mean)),
        ("slip", _u(slip_mean)),
        ("funding", _u(funding_mean)),
        ("net", _u(net_mean)),
        ("floor_net", _u(floor_mean)),
        ("matched_mean", _u(matched_mean)),
        ("random_median", _u(random_median)),
        ("signal_premium", _u(signal_premium_mean)),
        ("entry_premium", _u(entry_premium_mean)),
        ("exit_premium", _u(exit_premium_mean)),
        ("failed", failed),
        ("verdict", verdict),
    ])
