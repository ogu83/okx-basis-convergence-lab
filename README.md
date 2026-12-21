# OKX spot and perpetual convergence

**FAIL.** In this offline study the perpetual premium narrowed, but the four fills cost more than the price gap returned. The registered rule is closed.

On the 149 completed simulations, spot and perpetual prices converged enough to earn 0.2370% of reserved capital before costs. Fees took 0.1488% and modeled slippage took 0.3839%. The mean net was **−0.2958% per completed trade**. Even the fixed 10 basis point slippage diagnostic returned −0.1109%.

The overall result was −5.0778% per attempt. The registered stress assumption explains 4.8980 percentage points of that loss. Read the [review](docs/review.md) for the distinction between the stress screen and execution losses.

[Question](IDEA.md) · [Frozen protocol](SPEC.md) · [Results and gates](docs/result.md) · [DeepSeek prompts](docs/coding_task/)

## What was tested

A 1.5% perpetual premium had to persist through two active one-minute bars. After one minute the study simulated buying 100 USDT of spot and shorting the same base quantity. It aimed to close both after 30 minutes, allowing five extra minutes to find active bars. No spot borrowing, live orders, private APIs or holdout scoring.

Both the premium and the cash flows matter. The premium divides the price gap by spot. Cash PnL depends on the absolute change in that gap at fixed quantity. Returns divide the cash PnL by capital reserved for both legs.

## Reproduce locally

The [pump lab](https://github.com/ogu83/okx-pump-detector-lab/tree/7f2056de32d943e3c81840b70fcdb4bc11b4a2e8) documents the snapshot build. The market files are excluded from Git. A fresh download can differ from the study archive. The loader checks the manifest and file hashes before scoring.

Use the sibling pump lab's pinned `data/snapshots/stage-0-dev-v2` and Python 3.11.9 environment with NumPy 2.4.6, pandas 3.1.2, PyArrow 26.0.1 and pytest 9.2.0. Run from this repo in PowerShell. The output directory must be fresh.

```powershell
$py = '..\okx-pump-detector-lab\.venv\Scripts\python.exe'
& $py -B -m pytest -q
& $py -B study.py --out runs/reproduction
& $py -B audit.py runs/reproduction
& $py -B report.py runs/reproduction/report.json
Get-FileHash runs/reproduction/report.json, runs/reproduction/controls.npy
```

`archive.py` reuses the verification and identity functions from Lab 3. `data.py` builds the minute grids. `core.py` applies the rule and fills. `metrics.py` calculates the gates. The saved control matrix has one row per attempt and one column per random schedule, with NaN for unmatched rows. All data and runs stay local. The engine and audit require no network or model access.
