# Atomic Decay

A turn-based board game for 2–4 players. Put marbles ("particles") into cells; a full cell bursts, sends one to each neighbour and captures it. The reactor heats up, tiles melt into plasma, and the last player with atoms wins.

## Rules
1. On your turn, place one particle in an empty cell or in one of yours. You may also use the laser and graphite first; only placing ends the turn.
2. A cell needs as many particles as it has neighbours (shared sides). Full, it bursts: one particle to each neighbour, which becomes yours.
3. One particle short, a cell is **activated**. It bursts by itself on the third of its owner's turns after that, before they play.
4. **Pressure** = atoms next to an activated atom / all cells that aren't plasma. The gauge stays still during a chain and updates when it ends. If it reads above 30%, **every** tile that splits in the next chain (a move, a decay burst or a laser) turns into **plasma** (developer options can check it live, or at the chain's end, instead).
5. Plasma can't be played on and absorbs particles. It fades to black with a faint purple glow and is playable again on the 8th turn after it melted (all players' turns counted). If every tile is plasma, nobody wins. After a chain, plasma more than 2 layers deep turns back into tiles.
6. **Laser:** bursts one of your atoms and always leaves plasma. Earned by a burst from your own tap; hold 1. After firing, you wait 10 of your moves to fire again (you can still earn the next one meanwhile). It sits under a cover: one tap opens it, the next arms it.
7. **Graphite:** a rod on one wall absorbs one particle. Earned every 2nd own turn; hold 2. Atoms behind a standing rod add no pressure. Not usable above 75% pressure (developer options can lock the laser there too).

Boards: square, hexagon, triangle (beta), pentagon (beta). Columns and rows are chosen on the setup screens (online: by the host, in the room).

## Play
- **Bot:** you against 1–3 bots. **Human:** 2–4 people pass one phone.
- **Online:** flip the Internet switch, press Start to open a room, share the code. Friends open the same way and press *Join a friend's room*. The host's developer options apply to everyone and are locked for that room. A dropped player has 30 s to reconnect; after that, or if they leave, their atoms are removed.
- **Developer options** (main menu): the balance numbers, saved on the phone.

## Run
Single page, no build: `python3 -m http.server` in this folder, then open http://localhost:8000. GitHub Pages serves `slop/atomic-decay/` as is.

## Code
- `index.html`: `<script id="engine">` is the pure rules (`RULES`, `BOARDS`, `Engine`); the second script is the page and online play.
- Online is peer to peer (PeerJS). The host checks every move; only moves travel, each with a hash of the resulting state, and a mismatch resends the whole state.
- Atom kinds: only `basic` (`ATOMS`). Anything another kind would need throws `unimplemented: …`.
- `sw.js`: offline play and install.

## Tests
- `node tests/engine.test.js`: rules, and bot games on every board.
- `sh tests/e2e/run.sh`: Playwright at phone size, with a stand-in for PeerJS (needs `pip install playwright`).

## Not done yet
- Online has only run against the stand-in, not between two real phones.
- Absorbing plasma makes long games (typically 50 turns on square, 200+ on triangle).
- One bot level, looking one move ahead. Undo only offline.
- No custom TURN relay setting (the old build had one), so some mobile networks may not connect.
- Atom kinds and diagonal bursts.
