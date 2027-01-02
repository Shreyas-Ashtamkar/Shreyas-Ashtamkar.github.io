# Atomic Decay

A turn-based board game for 2–8 players. Put marbles ("particles") into cells; a full cell bursts, sends one to each neighbour and captures it. The reactor heats up, tiles melt into plasma, and the last player with atoms wins.

## Rules
1. On your turn, place one particle in an empty cell or in one of yours. First you may use **one** power. Placing ends the turn; so does firing a laser, or reinforcing or removing a rod.
2. A cell needs as many particles as it has neighbours (shared sides). Full, it bursts: one particle to each neighbour, which becomes yours.
3. One particle short, a cell is **activated**. Its owner has a few turns to use it, set by the cell shape (sides minus 2: triangle 1, square 2, pentagon 3, hexagon 4, and Alloy 2; one more on Stable); left unused, it bursts by itself. It pulses from 1 s down to 0.4 s as that nears (Settings can also write the turns left as a number, with or without the glow).
4. **Plasma pressure** ("pressure" for short) = heat / all cells. An activated atom is 1; a plasma cell is the share of its cooling still left (with 6 turns: 5/6, then 4/6, down to 0). The gauge updates when a chain ends. Above 40% on square and triangle boards, 35% pentagon, 30% Alloy, 27% hexagon (every level), splits turn their cells into **plasma**, except the split that starts a chain.
5. Plasma can't be played on and absorbs particles. It is playable again on the 6th turn after it melted (2nd on triangle boards). If every tile is plasma, nobody wins.
6. **Lasers** (Meltdown): one battery of 2 charges per player per game on every board, never recharged. One button: **Energizer** (bursts any atom at once and leaves plasma), then **De-energizer** (removes any atom, except a player’s last one, and leaves plasma, with no split), then off. Colour never changes. Lasers open after your first 3 turns. Firing uses up your turn, and you need an atom on the board to fire.
7. **Control rods** (Meltdown, 2 a game, 3 on hexagons; one button: press for +, again for −, again for off): place on any wall that doesn't cut the board in two. A rod absorbs one particle. Placing is free. Reinforcing (3 particles) uses no new rod but ends your turn, even on the rod you just placed. So does taking back a normal rod, anyone's, uses your whole move (not before you have placed your first particle); taking one adds it to your stock, the only way to get more. A reinforced rod can't be taken. An atom with a rod on its cell never bursts by itself.
8. **Extinguisher** (Critical and Meltdown): you start with none and earn one when your own tap sets off 3 or more splits; hold at most 2 (3 on large boards, 4 on the biggest). It clears one plasma tile, or freezes an atom: its countdown stops for 3 turns and the cell can't turn to plasma, even if it splits. Ice never stops a split. A laser melts all of it at once, and that shot leaves no plasma there. It stays on the cell for its 3 turns, apart from the atom's own countdown.
9. One power a turn. Developer options: triangle boards (beta), Fuse and Coupled cores (pre-alpha).

**First visit:** a short spoken welcome (`tour.js`) with clips played by the engine; the first turn to Critical or Meltdown, and the first flip of Internet, each get a short one of their own (Next, Back, Pause, Skip; replay them from How to play, Tutorial). After an update, a *What’s new* card shows the top of [RELEASES.md](RELEASES.md) once.

**Levels** (console knob; online the host chooses): *Stable* has only the countdown (one turn longer than the other levels). *Critical* adds plasma and the extinguisher. *Meltdown* adds lasers and control rods. Every part can be changed in Configuration. **Bots** are Easy, Medium or Hard, set per bot in Configuration.

Every cell has equal sides and none is cut at the rim: the hexagon board is a hexagon, the triangle board a triangle without its three corner cells (a developer option adds these tips; each splits on its first particle), the pentagon board a Cairo weave. Every other cell has at least two neighbours.

**Special boards** (inside Alloy): 21 hand-drawn picture boards, shapes and the letters of ATOMIC DECAY, in 1 or 2 fixed sizes. They follow the Alloy rules.

**Alloy** is a board of several cell shapes, triangle to octagon, with the mix picked in Configuration (`ALLOYS`, `mixBoard`). 53 of the 57 mixes work; hexagons, heptagons and octagons need a smaller shape among them. 3+4, 3+6, 4+8 and 3+4+6 sides are exactly regular, the rest slightly uneven. Each mix has a repeating pattern and about 20 sizes from 15 to 72 cells. Rules as on squares (countdown, stocks); above 36 cells plasma starts later, as on hexagons. A cell too small for a finger also takes taps just outside it (`cellAt`).

The window on the game screen is cut to the board's outline (`shapeOf`, `frame`). The gaps between cells carry a slow blue-green light (`pools`); it turns violet past the plasma line.

A board is best for as many players as its cells have corners (triangle 3 … hexagon 6); with more, a small tip suggests another shape. A yellow sign in Configuration marks players who have no safe start (a cell touching no other starter, even at a corner) and offers a bigger size.

Board shape, size (every board that fits the screen, by cell count) and plasma level are chosen on the setup screens, and plasma, lasers, control rods and the extinguisher can each be switched off. Online, the host chooses.

## Play
- **Main menu**: the landing page. Play (opens the console), Tutorial, How to play (a page-turning manual, `manual.js`, with Try it buttons that open the matching lesson), History, Credits and the repo link. Its reactor is a toy: tap to add particles, pull the control rod down. At the bottom: the version and Developer options.
- **Console**: game setup (players, board, level, Start). Exit and the end card return here. Settings (gear, also in game): glow, numbers (one of the two stays on), fast, sound, loading screen, and a folded Accessibility section, all off by default and per device: fill guide (particles a cell still needs to activate) and health bar (the countdown as a bar instead of a number). Start always plays with the last settings; the round Configure button changes them.
- **Setting up reactor**: nothing is locked. Starting a game on this device shows the reactor being set up for about 5 s ("How to play" opens the manual and the game waits until it closes); the real board is behind the glass, the mist clears, and the zoom lands on it. Settings can turn it off. Online it only covers real waits.
- **Hint line**: one line above the board (still when it fits, running when it does not) on what to do next, in a player's first turns and when a power is picked; after 10 idle seconds, whose turn it is.
- **Tutorial** (main menu): 12 set positions that open one by one. They run on the real engine with default rules, and progress is saved on the device. Each opens with short steps that point at the board (`say` in `LESSONS`), then the goal. After two misses, Show me plays the answer. No level is locked: every level can be played at once.
- If every person is knocked out while bots play on, you can watch or start again.
- **Bot:** you against 1–7 bots. **Human:** 2–8 people pass one phone.
- **Online:** flip the Internet switch, press Start to open a room, share the code. Friends open the same way and press *Join a friend's room*. The host's developer options apply to everyone and are locked for that room. A dropped or reloaded player has 30 s to reconnect; after that, or if they leave, their atoms are removed.
- **Keyboard:** arrows move on the board, Page Up/Down or `[` `]` step through every cell or wall, Enter plays, Escape cancels a power. The focused cell or wall is described for screen readers.
- **Developer options** (main menu, beside the version): the balance numbers, saved on the phone.


## Look
`theme.css` and `img/` hold the reactor console theme: photos of modelled metal parts, stretched round their corners. The layout of the console and the game screen is there too; pop-ups are laid out in `index.html`. `switches.js` draws the moving switches: each is a small canvas that only ever shows one whole photo, so nothing flickers. The manual takes its numbers and the developer options from the game itself.

## Run
Single page, no build: `python3 -m http.server` in this folder, then open http://localhost:8000. GitHub Pages serves `slop/atomic-decay/` as is.

## Code
- `index.html`: `<script id="engine">` is the pure rules (`RULES`, `BOARDS`, `Engine`); `<script id="lessons">` is the levels and lessons; the last script is the page and online play.
- Online is peer to peer (PeerJS). The host checks every move; only moves travel, each with a hash of the resulting state, and a mismatch resends the whole state.
- Atom kinds: only `basic` (`ATOMS`). Anything another kind would need throws `unimplemented: …`.
- `sw.js`: offline play and install.

## Tests
- `node tests/engine.test.js`: rules, and bot games on every board.
- `node tests/lessons.test.js`: every lesson's answer still wins (`--search` also counts winning first moves).
- `node tests/review.test.js` and `tests/e2e/review.py`: one case for each review finding.
- `sh tests/e2e/run.sh`: Playwright at phone size, with a stand-in for PeerJS (needs `pip install playwright`).

## Not done yet
- Online has only run against the stand-in, not between two real phones.
- Absorbing plasma makes long games (typically 50 turns on square, 200+ on triangle).
- One bot level, looking one move ahead. Undo only offline.
- No custom TURN relay setting (the old build had one), so some mobile networks may not connect.
- Atom kinds and diagonal bursts.
