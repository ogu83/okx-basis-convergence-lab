# Lab 4 | OKX premium convergence | FAIL

Across 245 signals, 161 filled and 84 missed entry. The mean net return per attempt was -5.0778% on reserved capital. This is an event study. Overlapping events can use the same capital in this calculation.

## Gates

| gate | value | result |
|---|---|---|
| filled entries at least 200 | 161 | fail |
| distinct signal dates at least 40 | 37 | fail |
| entry fill rate at least 90 percent | 65.7143% | fail |
| terminal events zero | 12 | fail |
| mean net positive | -5.0778% | fail |
| mean net before 2022-10-15 positive | -5.6724% | fail |
| mean net from 2022-10-15 positive | -3.3965% | fail |
| bootstrap lower bound positive | -8.5495% | fail |
| matched coverage at least 90 percent | 99.1837% | pass |
| controls beaten at least 951 of 1000 | 491 | fail |
| single swap share at most 25 percent | 55.9184% | fail |

## Mean return components

| component | per attempt |
|---|---|
| gross convergence | 0.1441% |
| fee contribution | -0.0905% |
| slip contribution | -0.2335% |
| funding contribution | 0.0000% |
| stress contribution | -4.8980% |
| net | -5.0778% |

## Mean premiums on completed trades

| premium | mean |
|---|---|
| signal | 2.3992% |
| entry | 2.1203% |
| exit | 1.6265% |
| premium drop in one minute (percentage points) | 0.2789 |
| premium drop during hold (percentage points) | 0.4937 |

## Control and resampling

| metric | value |
|---|---|
| controls beaten out of 1000 | 491 |
| matched mean net | -5.1148% |
| random median | -4.8382% |
| 2.5th percentile of 10,000 day-block means | -8.5495% |
| fixed ten bp slippage floor net | -4.9654% |
| top swap concentration | 55.9184% |
| top swap | BABYDOGE-USDT-SWAP#OLD#1669370571881 |

The random comparison used 243 attempts with alternatives in the same UTC hour on a different date. The planned hold was 30 minutes, with a maximum five-minute exit delay.

## Counts by reason

| reason | count |
|---|---|
| completed | 149 |
| entry | 84 |
| exit | 11 |
| liquidation | 1 |

## Top swap IDs by count

| swap ID | count |
|---|---|
| BABYDOGE-USDT-SWAP#OLD#1669370571881 | 137 |
| WEMIX-USDT-SWAP#OLD#1670490218589 | 15 |
| SWRV-USDT-SWAP | 13 |
| FITFI-USDT-SWAP#OLD#1724313759359 | 13 |
| KISHU-USDT-SWAP#OLD#1744099741643 | 10 |
| UMA-USDT-SWAP | 8 |
| ANC-USDT-SWAP | 7 |
| MIR-USDT-SWAP | 7 |

SHA256 5d8dd31e857ca84a4aa44b70d51385bdd214001999ccc930a2e242fc80c41232
