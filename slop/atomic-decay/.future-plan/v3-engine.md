# Atomic Decay — v3 engine plan (rough, aspirational)

**Superseded (2026-12-27):** the game now follows the cockpit design; its rules are in ../README.md. Kept for history.

Status (2026-12-26): auto-decay is built; Beam and Graphite are next phase (engine support exists, switched off, with shared charges instead of a per-type inventory). v2 (PR #13) keeps the classic Chain Reaction rules; everything below is a rewrite-level change, so it ships as v3 on its own branch.

## Why v3, not v2
- v2 engine is pure + tested + hash-synced online: `cnt/own` typed arrays, `settle/move/forfeit`, FNV hash, `pack/unpack`.
- Decay, powers and per-cell timers add **state** (timers, power inventory, cooldowns) and **new move types** (not just "place orb"). That touches: Engine state, `pack/unpack`, `hash`, the online protocol (`move` becomes `{i, kind}`), the AI search (move generator, evaluation), undo/log, and the UI. Doing it inside v2 would break the "orbs conserved" invariant that the tests rely on.

## Rename
- Chain Reaction → **Atomic Decay** (title, manifest, SW cache prefix, README, folder `slop/atomic-decay/`). Done as a standalone fork; `chain-reaction/` stays live as its own game, no redirect.

## Rules (draft)
1. **Decay timer**: a cell that reaches critical mass ("activated") has `T` turns (the owner's own turns, configurable 2–6) before it self-decays: it detonates on its own, same as a chain step. Timer shown on the cell (ring / number).
2. Timer starts when the cell becomes *loaded* (cnt = cap−1) or when activated — decide by playtest. Default: starts when loaded.
3. A cell's timer resets if its orb count changes owner or drops.
4. **Powers** (each player starts with 0; earn one every N moves or by chains ≥ k; max 1–2 held; one use per turn instead of placing an orb):
   - **Beam**: pick a cell; give it enough neutrons to instantly activate (jump to critical mass) → starts a chain now.
   - **Graphite**: pick a cell; absorb its neutrons, reduce count to 1 (keeps owner) and clear its decay timer. Defensive.
   - Later ideas: Shield (cell can't be captured for 1 round), Fission split, Control rod (freeze a region).
5. Orb conservation no longer holds with Beam/Graphite → replace the invariant with "state is fully derived from the move list" (determinism) so online lockstep + hash resync still work.

## Engine changes
- State adds: `timer: Int8Array(N)` (−1 none), `powers: Uint8Array(n*K)`, `turn` counter, `earned` progress per player.
- Moves: `{t:'place', i}` | `{t:'power', k, i}`. `Engine.legal(s, move)`, `Engine.move(s, move)`.
- Step order per turn: apply move → settle chain → tick timers → settle decays (loop until stable) → win check → advance player.
- `pack/unpack/hash/clone` include new fields; bump `PROTO` version in the online hello so mismatched clients refuse to play.
- Keep the engine pure/DOM-free and keep the node test harness; add property tests (determinism, termination with decay, hash equality after replay).

## AI changes
- Move generator includes powers; evaluation adds timer pressure (cells about to decay are liabilities/opportunities) and power value.
- Depth budget will drop (bigger branching) — keep time-boxed iterative deepening; Easy/Medium stay shallow.

## Online
- Protocol: `move` carries the kind; AI seats still run on the host. Spectator/rejoin unchanged (state snapshot includes timers/powers).

## UI/UX
- Power tray under the board; tap a power then a cell. Timer ring on cells. Sound: Geiger-style ticks as timers near zero; beam zap; graphite thunk.
- Accessibility: timers and powers announced via aria-live; shapes mode shows timers as numbers.

## Rollout
1. Land v2 (PR #13) as-is.
2. New branch `atomic-decay-v3` off main: engine + tests first (no UI), then UI, then AI, then online/proto bump. (Rename already done in the fork.)
3. Playtest decay length and power economy before locking numbers.

## Open questions
- Does decay hurt the loaded cell's owner only, or can it flip the board for the opponent (it captures neighbours like any detonation)?
- Is Beam too strong on turn 1? (cooldown / minimum turn / cost)
- Power earning: per N moves vs per chain size vs both.
