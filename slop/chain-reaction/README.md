# Chain Reaction

Single-page game, served as-is by GitHub Pages: `slop/chain-reaction/`.

- `index.html` is the whole game. Three blocks inside it: `#engine` (pure rules, no DOM), `#ai-src` (CPU, copied into a Web Worker at runtime) and `#app` (UI, sound, online).
- `sw.js`, `manifest.webmanifest`, `icon-*.png` make it installable and playable offline (optional; the game works without them).
- Tests: `node slop/chain-reaction/tests/engine.test.js` (loads the engine and CPU straight out of `index.html`).
- Online play uses PeerJS (free public signalling) with Google/Twilio STUN. If a strict network can't connect, add your own TURN server in the browser console on both devices:
  `localStorage.setItem('cr-ice', JSON.stringify([{urls:'turn:HOST:PORT', username:'USER', credential:'PASS'}]))`
