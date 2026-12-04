# Chain Reaction

Single-page game, served as-is by GitHub Pages: `slop/chain-reaction/`.

- `index.html` is the whole game. Three blocks inside it: `#engine` (pure rules, no DOM), `#ai-src` (CPU, copied into a Web Worker at runtime) and `#app` (UI, sound, online).
- `sw.js`, `manifest.webmanifest`, `icon-*.png` make it installable and playable offline (optional; the game works without them).
- Tests: `node slop/chain-reaction/tests/engine.test.js` (loads the engine and CPU straight out of `index.html`).
- Online play uses PeerJS (free public signalling) with Google/Twilio STUN. If a strict network can't connect, add your own TURN server in the browser console on both devices:
  `localStorage.setItem('cr-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`

## Menu & online rules
- Menu is progressive: Friends/AI → (AI level | Online/Pass n Play → Host/Join) → players, AI count, grid.
- Online AI seats are played by the host and broadcast like normal moves.
- Room code goes in the URL (`#CODE`); refreshing a guest tab rejoins its seat. Hosts may pick a custom 3–10 char code (A–Z, 0–9); it fails if the code is already taken on the PeerJS broker.
- A dropped player gets 15 s to reconnect. After that, if fewer than 2 humans would remain the game is abandoned (no winner, no stats); otherwise that seat forfeits.

## Tests
- Engine/AI: `node slop/chain-reaction/tests/engine.test.js`
- End-to-end (Playwright, mock PeerJS, offline): `slop/chain-reaction/tests/e2e/run.sh` — covers menu flow, CPU, undo/hint, 3-player online, rejoin, abandon-on-disconnect, AI seats, custom codes, offline PWA.
