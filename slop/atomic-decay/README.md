# Atomic Decay

Chain Reaction v3. A standalone fork of `slop/chain-reaction/` (taken at `5e947f9`): nothing is shared at runtime, and storage keys (`ad-*`), the offline cache (`ad-v*`) and online room ids (`adx-*`) are its own. Fixes do not flow between the two. The v3 plan is in `.future-plan/v3-engine.md`.

## Auto-decay (v3)
- A loaded cell (one orb short of bursting) gets a timer, shown in its corner. Default 2 turns, counted across all players; the lobby's **Decay** dial sets Off or 2–6.
- At 0 it bursts like a normal explosion, taking its neighbours for its owner. The timer restarts if the cell changes owner or stops being loaded.
- Beam and Graphite are built into the engine but switched off (next phase). A move is one integer, `kind*N+cell`.

Single-page game, served as-is by GitHub Pages: `slop/atomic-decay/`.

- `index.html` is the whole game. Three blocks inside it: `#engine` (pure rules, no DOM), `#ai-src` (CPU, copied into a Web Worker at runtime) and `#game` (UI, sound, online).
- `sw.js`, `manifest.webmanifest`, `icon-*.png` make it installable and playable offline (optional; the game works without them).
- Tests: `node slop/atomic-decay/tests/engine.test.js` (loads the engine and CPU straight out of `index.html`).
- Online play uses PeerJS (free public signalling) with Google/Twilio STUN. If a strict network can't connect, add your own TURN server in the browser console on both devices:
  `localStorage.setItem('ad-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`

## Menu & online rules
- **Atomic menu (default).** Big on phones (the reactor is ~85% of the screen width). Three icon atoms orbit a decorative core: **Bots** (robot), **Pass n Play** (two people), **Online** (globe). Icons are flat line drawings that hum with a slow vibrate (no spin). **Bots** grows two satellites upward, *You vs Bots* and *Bots vs Bots*, while the reactor glides down; **Pass n Play** opens its lobby straight away; **Online** grows *Host* and *Join* downward while the reactor glides up, and Join grows a room-code field with its own **Join** button. The core takes no taps. **Settings** is a big gear in the top-right corner.
- **Classic menu** toggle sits bottom-left on the menu screen. It swaps to the original card menu; the choice is saved in settings (`menu: 'atom' | 'classic'`). Both faces drive the same `cfg`, so switching keeps your picks, and the name/room-code inputs and status line move to whichever face is showing.
- Classic menu: Friends/AI → (Online/Pass n Play → Host/Join) → Set up game / Create room. Every game option lives in the lobby.
- **Your name lives in Settings only** (Settings is reachable from the menu, the game and every lobby via its gear). It is sent to the room when you join and again whenever you save it; lobby rows show it read-only.
- **Setup lobby (every mode).** A grid dial on top (small / medium / large / custom with steppers), then one row per player: a colour dot, a name, and for CPUs their own level (easy / medium / hard). Tap a dot to step to the next free colour; two players never share one. **+ Player** and **+ CPU** add rows, × removes one; the list *is* the player count.
  - Grid default follows the table: 2 players → small, 3–4 → medium, 5+ → large. Once the grid is picked by hand it sticks for that lobby.
  - **You vs Bots**: you + 1–7 bots. **Pass n Play**: up to 8 seats, any mix of people and bots (at least one person). Palette: 7 colours + white. Start launches at once.
  - **Bots vs Bots**: 2–8 bots, each with its own colour and level. Start runs a match you only watch: board taps do nothing; Undo, Hint and Restart are hidden. The winner shows for ~3 s, then it returns to the lobby, which keeps a record per colour (in localStorage, with Reset): a wins table and three achievements: 💥 **Destroyer** (most enemy atoms captured), 🩹 **Most destroyed** (most atoms lost), ⛓ **Chain master** (biggest chain: most explosion waves from one move).
  - **Pass n Play roster**: names belong to colours. + Player picks the next free colour and brings that colour's saved friend, or a random name that is then saved with it. Rename a row to rename that colour's friend; tap a dot and the row takes the new colour's friend. The roster is saved with the setup in localStorage, so the same friends come back next time.
  - **Online**: up to 4 people + up to 3 bots (7 seats, 7 colours). Only the host adds bots, sets their levels and the grid. Each person sets their own name and colour.
  - **Bots think like people**: every bot turn (any mode, online too) waits a random 0.5–2 s about 7 times in 10 and 2–3 s otherwise, never tied to how busy the board is.
  - Setups are remembered between visits (`ad-setup` in localStorage).
- Room code goes in the URL (`#CODE`); refreshing a guest tab rejoins its seat. Hosts may pick a custom 3–10 char code (A–Z, 0–9); it fails if the code is already taken on the PeerJS broker.
- **Room code**: shown in a box with a pencil (host) and a copy-link icon ("Invite link copied" toast). Edit it, then **Save** to reopen the room under the new code (address bar and invite follow); leaving the field or Esc reverts. If the host loses the signalling server, it reconnects by itself ("Reconnecting to the room server…"); players already in stay connected.
- **Lobby ("Reactor")**: a status light shows the room starting (amber), live or offline. Next to the title the host has two icons: **stop/start** (■ while the room is open, ▶ when it is stopped) and **restart**. The room code is shown big; the host can retype it (letters/digits, 3–10) and restart, or press Enter, to reopen under that code (restart lights up when the code was edited). The host's room options live here as dials (Friends, CPU, CPU level, Grid); changing one resets everyone's Ready. Guests see the same dials read-only. Everyone can edit their name in the lobby.
- **Starting online**: guests get a Ready toggle and never see Start. The host's **Start** stays disabled until at least one guest has joined and every guest is Ready; nothing auto-starts. A new joiner, a CPU/grid change or an un-ready disables Start again. A 5th person is told the room is full.
- When a game ends, **Back to lobby** (any player) returns everyone to a clean lobby: empty board, ready flags reset, first move rotates to the next seat.
- Leaving a live game (Menu) or restarting asks for confirmation first. Online Restart is host-only and sends everyone to the lobby.
- Online AI seats are played by the host and broadcast like normal moves.
- A dropped player gets 15 s to reconnect. After that, if fewer than 2 humans would remain the game is abandoned (no winner, no stats); otherwise that seat forfeits.

## Online sync model
- The host is the sequencer. A guest whose turn it is plays its own move **immediately** (optimistic) and sends the intent; the host validates it, numbers it (`q` = move counter) and broadcasts `ev` to everyone. For the mover, `ev` is just the ack. If the host disagrees (`ev` for that `q` differs, or a `rej`), or stays silent for 6 s (one re-send after 1.5 s), the guest rolls back to a host snapshot. Other guests only ever play host events.
- **Heartbeat:** while it is a human guest's turn the host sends `hb {q, hash}` every 1.5 s and the guest answers `pong`. The hash lets the mover notice drift; no pong for 4.5 s marks the guest away (the usual 15 s grace follows) and an answer brings them back.
- **Animation speed is fixed online** (the Settings buttons are disabled while a game is live), so every client finishes a chain at about the same time.
- Guests play events strictly in order. After each event the host sends `sync {q, hash}`; a mismatch, or a stall where the host is ahead and nothing is playing, makes the guest ask for a snapshot.
- The host only sends snapshots between events (never mid-explosion); a request that arrives mid-chain waits until the chain settles.

## Connectivity (Wi-Fi vs mobile data)
- Direct peer-to-peer fails on many Wi-Fi networks (client isolation, strict NAT); mobile data usually works. The fix is a TURN relay.
- Settings → **Online relay**: a TURN server, username and password (e.g. `turn:relay.example.com:3478`). When the host has one, **Copy invite link** adds `?relay=…&user=…` before `#CODE` (never the password). A guest opening that link is asked for the relay password before connecting (or can **Skip** to try without); it is remembered on that device, and *Forget saved relay passwords* clears it (and removes any TURN entries from the Advanced ICE JSON, so what stays is valid; a room already open keeps working). A TURN API URL or ICE-servers JSON still works under *Advanced*, but is not shared in invites. The relay stays optional.
- Console alternative: `localStorage.setItem('ad-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`

## Tests
- Engine/AI: `node slop/atomic-decay/tests/engine.test.js`
- End-to-end (Playwright, mock PeerJS, offline): `slop/atomic-decay/tests/e2e/run.sh` — covers auto-decay online (`decay.py`), the atomic menu (`atom.py`), classic menu flow, CPU, undo/hint, 3-player online, lobby/ready/back-to-lobby, rejoin, abandon-on-disconnect, AI seats, custom codes, offline PWA. `tests/e2e/stress.py N LATENCY_MS MOVES` hammers online play with injected latency and checks every client ends with the same hash and the same number of explosion animations.

## Play aids
- **Turn line**: "Your turn" when it's yours; anyone else (person or bot) "… is thinking"; Pass n Play shows whose turn it is. Until a player's first move, a tip says *Tap an empty cell or one you own*; a tap that does nothing explains why.
- **Heat glow** (Settings): an atom 1–3 orbs from bursting has a soft round glow in its owner's colour behind it, brightest at the centre (0.40 / 0.38 / 0.36) and easing smoothly to nothing at the rim, like a field falling off. 1 away: the biggest (radius 1.25 cells), vibrating in step with the atom; 2 away: much smaller; 3 away: smaller still. One board-wide SVG layer under the orbs. Auto (on against bots, off online and in Pass n Play) / On / Off. Online, the host's *On* applies to everyone.
- **Bot thinking** (Settings): on = human pace (0.5–3 s), off = bots move almost at once. Online, the host's switch decides.
- Bot difficulty badges cycle Easy → Medium → Hard with *Tap to change difficulty* underneath.
- **Join failures** say which problem it is (room not found / room server unreachable / host unreachable) and offer **Retry** with the same code.
