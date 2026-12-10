# Chain Reaction

Single-page game, served as-is by GitHub Pages: `slop/chain-reaction/`.

- `index.html` is the whole game. Three blocks inside it: `#engine` (pure rules, no DOM), `#ai-src` (CPU, copied into a Web Worker at runtime) and `#game` (UI, sound, online).
- `sw.js`, `manifest.webmanifest`, `icon-*.png` make it installable and playable offline (optional; the game works without them).
- Tests: `node slop/chain-reaction/tests/engine.test.js` (loads the engine and CPU straight out of `index.html`).
- Online play uses PeerJS (free public signalling) with Google/Twilio STUN. If a strict network can't connect, add your own TURN server in the browser console on both devices:
  `localStorage.setItem('cr-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`

## Menu & online rules
- **Atomic menu (default).** Three atoms orbit a core: **Settings** (a gear; opens Settings), **Offline** and **Online**. Offline grows two bonded satellites, **CPU** and **Pass n Play**, each opening its setup lobby; Online grows **Host** (straight into the lobby) and **Join** (grows a room-code field). The reactor glides away from the open branch; tap the atom again to fold it back. The core stays grey with what's missing and lights up as **Join**.
- **Classic menu** toggle sits bottom-left on the menu screen. It swaps to the original card menu; the choice is saved in settings (`menu: 'atom' | 'classic'`). Both faces drive the same `cfg`, so switching keeps your picks, and the name/room-code inputs and status line move to whichever face is showing.
- Classic menu: Friends/AI → (Online/Pass n Play → Host/Join) → Set up game / Create room. Every game option lives in the lobby.
- **Your name lives in Settings only** (Settings is reachable from the menu, the game and every lobby via its gear). It is sent to the room when you join and again whenever you save it; lobby rows show it read-only.
- **Setup lobby (every mode).** A grid dial on top (small / medium / large / custom with steppers), then one row per player: a colour dot, a name, and for CPUs their own level (easy / medium / hard). Tap a dot to step to the next free colour; two players never share one. **+ Player** and **+ CPU** add rows, × removes one; the list *is* the player count.
  - Grid default follows the table: 2 players → small, 3–4 → medium, 5+ → large. Once the grid is picked by hand it sticks for that lobby.
  - **VS CPU**: you + 1–7 CPUs. **Pass n Play**: up to 8 seats, any mix of humans and CPUs (at least one human). Palette: 7 colours + white. Start launches at once.
  - **Pass n Play roster**: names belong to colours. + Player picks the next free colour and brings that colour's saved friend, or a random name that is then saved with it. Rename a row to rename that colour's friend; tap a dot and the row takes the new colour's friend. The roster is saved with the setup in localStorage, so the same friends come back next time.
  - **Online**: up to 4 people + up to 3 CPUs (7 seats, 7 colours). Only the host adds CPUs, sets their levels and the grid. Each person sets their own name and colour.
  - Setups are remembered between visits (`cr-setup` in localStorage).
- Room code goes in the URL (`#CODE`); refreshing a guest tab rejoins its seat. Hosts may pick a custom 3–10 char code (A–Z, 0–9); it fails if the code is already taken on the PeerJS broker.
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
- Settings → **Online relay**: paste a TURN credentials URL (e.g. a free Metered/Open Relay `…/api/v1/turn/credentials?apiKey=…`) or an ICE-servers JSON array. Do it on both devices. Without it the game uses public STUN only and says so when a connection stalls.
- Console alternative: `localStorage.setItem('cr-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`

## Tests
- Engine/AI: `node slop/chain-reaction/tests/engine.test.js`
- End-to-end (Playwright, mock PeerJS, offline): `slop/chain-reaction/tests/e2e/run.sh` — covers the atomic menu (`atom.py`), classic menu flow, CPU, undo/hint, 3-player online, lobby/ready/back-to-lobby, rejoin, abandon-on-disconnect, AI seats, custom codes, offline PWA. `tests/e2e/stress.py N LATENCY_MS MOVES` hammers online play with injected latency and checks every client ends with the same hash and the same number of explosion animations.
