# OKX spot and perpetual convergence

## Question

When a perpetual briefly trades well above spot, does enough of the premium remain one minute later to pay for buying spot, shorting the same coin quantity and closing both legs?

## Why try this

The pump lab lost money betting on the direction of a fast move. The funding lab identified coins with higher subsequent funding, but trading costs absorbed nearly all the payments. This experiment tests whether traders pay a large enough premium for immediate perpetual exposure that a slower participant can earn the difference as prices reconnect.

## First experiment

Use existing OKX development minute bars. Require a persistent positive premium and trading activity on both legs. Compare one fixed 30-minute hold after a delayed entry with matched random times. Measure how much premium disappears during the delay, how much the trade captures and how much goes to fees and slippage. Keep every failed entry visible.

## Risks and limits

A minute candle records the last trade. The spot and perpetual closes can be asynchronous. Violent moves can make actual fills, margin and partial execution much worse. The result is a screen for a later order-book study. No borrowing spot, no model training, no search over thresholds and no holdout access.

The local project is `okx-basis-convergence-lab`.
