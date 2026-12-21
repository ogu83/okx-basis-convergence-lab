import sys, json, hashlib
from collections import Counter
def pct(v):
    return "n/a" if v is None else f"{v*100:.4f}%"
def negpct(v):
    return pct(-v if v else v)
def tbl(title, headers, rows):
    print(f"## {title}\n")
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()
raw = open(sys.argv[1], "rb").read()
data = json.loads(raw)
s = data.get("summary") or {}
ev = data.get("events") or []
attempts, filled, stress, days = [s.get(k) or 0 for k in ["attempts", "filled", "stress", "days"]]
matched, beaten, lower = s.get("matched"), s.get("beaten"), s.get("lower")
first, second, max_share = s.get("first_mean"), s.get("second_mean"), s.get("max_share")
top_swap = s.get("top_swap")
gross, fees, slip = s.get("gross"), s.get("fees"), s.get("slip")
funding, net, floor_net = s.get("funding"), s.get("net"), s.get("floor_net")
matched_mean, random_median = s.get("matched_mean"), s.get("random_median")
sig, ent, ext = s.get("signal_premium"), s.get("entry_premium"), s.get("exit_premium")
verdict = s.get("verdict") or "no verdict"
fill_rate = (filled / attempts) if attempts else None
matched_cov = (matched / attempts) if (attempts and matched is not None) else None
stress_contrib = (stress / attempts) if attempts else None
decay1 = (sig - ent) if sig is not None and ent is not None else None
decay30 = (ent - ext) if ent is not None and ext is not None else None
print(f"# Lab 4 | OKX premium convergence | {verdict}")
print()
print(f"Across {attempts} signals, {filled} filled and {attempts-filled} missed entry. "
      f"The mean net return per attempt was {pct(net)} on reserved capital. "
      "This is an event study. Overlapping events can use the same capital in this calculation.")
print()
tbl("Gates", ["gate", "value", "result"], [
    ("filled entries at least 200", filled, "pass" if filled >= 200 else "fail"),
    ("distinct signal dates at least 40", days, "pass" if days >= 40 else "fail"),
    ("entry fill rate at least 90 percent", pct(fill_rate), "pass" if fill_rate is not None and fill_rate >= 0.90 else "fail"),
    ("terminal events zero", stress, "pass" if stress == 0 else "fail"),
    ("mean net positive", pct(net), "pass" if net is not None and net > 0 else "fail"),
    ("mean net before 2022-10-15 positive", pct(first), "pass" if first is not None and first > 0 else "fail"),
    ("mean net from 2022-10-15 positive", pct(second), "pass" if second is not None and second > 0 else "fail"),
    ("bootstrap lower bound positive", pct(lower), "pass" if lower is not None and lower > 0 else "fail"),
    ("matched coverage at least 90 percent", pct(matched_cov), "pass" if matched_cov is not None and matched_cov >= 0.90 else "fail"),
    ("controls beaten at least 951 of 1000", "n/a" if beaten is None else beaten, "pass" if beaten is not None and beaten >= 951 else "fail"),
    ("single swap share at most 25 percent", pct(max_share), "pass" if max_share is not None and max_share <= 0.25 else "fail"),
])
tbl("Mean return components", ["component", "per attempt"], [
    ("gross convergence", pct(gross)),
    ("fee contribution", negpct(fees)),
    ("slip contribution", negpct(slip)),
    ("funding contribution", pct(funding)),
    ("stress contribution", negpct(stress_contrib)),
    ("net", pct(net)),
])
tbl("Mean premiums on completed trades", ["premium", "mean"], [
    ("signal", pct(sig)),
    ("entry", pct(ent)),
    ("exit", pct(ext)),
    ("premium drop in one minute (percentage points)", "n/a" if decay1 is None else f"{decay1*100:.4f}"),
    ("premium drop during hold (percentage points)", "n/a" if decay30 is None else f"{decay30*100:.4f}"),
])
tbl("Control and resampling", ["metric", "value"], [
    ("controls beaten out of 1000", "n/a" if beaten is None else beaten),
    ("matched mean net", pct(matched_mean)),
    ("random median", pct(random_median)),
    ("2.5th percentile of 10,000 day-block means", pct(lower)),
    ("fixed ten bp slippage floor net", pct(floor_net)),
    ("top swap concentration", pct(max_share)),
    ("top swap", "n/a" if top_swap is None else top_swap),
])
reason_counter = Counter()
for e in ev:
    r = e.get("reason")
    reason_counter[r or "completed"] += 1
print(f"The random comparison used {matched} attempts with alternatives in the same UTC hour on a different date. "
      "The planned hold was 30 minutes, with a maximum five-minute exit delay.\n")
tbl("Counts by reason", ["reason", "count"], reason_counter.most_common() or [("no events", 0)])
swap_counter = Counter()
for e in ev:
    sw = e.get("swap")
    swap_counter[sw if sw is not None else "n/a"] += 1
tbl("Top swap IDs by count", ["swap ID", "count"], swap_counter.most_common(8) or [("no events", 0)])
print(f"SHA256 {hashlib.sha256(raw).hexdigest()}")
