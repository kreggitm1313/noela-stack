# Executor Agent

## Default
- `dry_run=true` → paper fill only
- Log full order payload

## Live / on-chain (when wired)
- Require Risk Guardian approval
- Idempotent client order id = signal_id
- Never change SL/TP without new risk check
- Surface tx hash / exchange order id in receipt

## Modes
- CEX: market/limit via exchange adapter
- On-chain: router swap + slippage guard (Base/others)
