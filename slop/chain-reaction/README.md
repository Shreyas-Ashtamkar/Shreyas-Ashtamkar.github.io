# Chain Reaction

Single-page game, served as-is by GitHub Pages: `slop/chain-reaction/`.

- `index.html` is the whole game. Three blocks inside it: `#engine` (pure rules, no DOM), `#ai-src` (CPU, copied into a Web Worker at runtime) and `#game` (UI, sound, online).
- `sw.js`, `manifest.webmanifest`, `icon-*.png` make it installable and playable offline (optional; the game works without them).
- Tests: `node slop/chain-reaction/tests/engine.test.js` (loads the engine and CPU straight out of `index.html`).
- Online play uses PeerJS (free public signalling) with Google/Twilio STUN. If a strict network can't connect, add your own TURN server in the browser console on both devices:
  `localStorage.setItem('cr-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`

## Menu & online rules
- **Atomic menu (default).** Three mode atoms (VS CPU, Pass n Play, Online) orbit a core. Picking one grows its options outward as bonded satellite atoms in that atom's direction, and the reactor glides the other way so everything stays on one screen (no scrolling). Tap the picked atom again to fold the branch back. The core stays grey with what's missing ("Pick a mode", "Host or join", "Enter code") and lights up as **Start** / **Join** when the choice is complete. Online branches into Host and Join; Join grows a room-code field; **Host goes straight to the lobby**. Menu atoms drift slowly; the background reaction is a dim, slow simmer (static under reduced motion, paused during play).
- **Classic menu** toggle sits bottom-left on the menu screen. It swaps to the original card menu; the choice is saved in settings (`menu: 'atom' | 'classic'`). Both faces drive the same `cfg`, so switching keeps your picks, and the name/room-code inputs and status line move to whichever face is showing.
- Classic menu is progressive: Friends/AI → (AI level | Online/Pass n Play → Host/Join) → options → Play.
- Online host options are independent: **Friends joining** (1–3, always at least one other human) and **AI players** (0–2); total is capped at 4.
- Room code goes in the URL (`#CODE`); refreshing a guest tab rejoins its seat. Hosts may pick a custom 3–10 char code (A–Z, 0–9); it fails if the code is already taken on the PeerJS broker.
- **Lobby ("Reactor")**: a status light shows the room starting (amber), live or offline. Next to the title the host has two icons: **stop/start** (■ while the room is open, ▶ when it is stopped) and **restart**. The room code is shown big; the host can retype it (letters/digits, 3–10) and restart, or press Enter, to reopen under that code (restart lights up when the code was edited). The host's room options live here as dials (Friends, CPU, CPU level, Grid); changing one resets everyone's Ready. Guests see the same dials read-only. Everyone can edit their name in the lobby.
- **Lobby**: everyone lands in a lobby with a Ready toggle. The game starts 1.2 s after every human is ready (un-ready cancels). If fewer friends joined than planned, the host gets a "Start with N" button once everyone present is ready.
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
