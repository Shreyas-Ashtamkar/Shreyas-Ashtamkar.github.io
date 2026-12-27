// Run: node slop/atomic-decay/tests/engine.test.js
// Loads the Engine and AI straight out of ../index.html so there is a single source of truth.
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const grab = re => { const m = html.match(re); if (!m) throw new Error('block not found: ' + re); return m[1]; };
const Engine = new Function(grab(/<script id="engine">([\s\S]*?)<\/script>/) + ';return Engine')();
const AI = new Function('Engine', grab(/<script type="text\/plain" id="ai-src">([\s\S]*?)<\/script>/) + '\nreturn AI;')(Engine);

let pass = 0, fail = 0;
const test = (name, fn) => { try { fn(); pass++; console.log('ok   ' + name); } catch (e) { fail++; console.log('FAIL ' + name + '\n     ' + e.message); } };
let seed = 12345; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
AI.setRandom(rnd); // seeded: AI tie-breaks are reproducible, so tests don't flake

test('8 players: turns cycle through all eight, colours are only seats', () => {
  const s = Engine.create(11, 7, 8), seen = [];
  for (let k = 0; k < 8; k++) { seen.push(s.cur); assert.strictEqual(Engine.move(s, k * 9), 0); }
  assert.deepStrictEqual(seen, [0, 1, 2, 3, 4, 5, 6, 7]); assert.strictEqual(s.cur, 0); assert.strictEqual(s.over, false);
  const u = Engine.unpack(Engine.pack(s)); assert.strictEqual(Engine.hash(u), Engine.hash(s));
});
test('critical mass = neighbour count', () => {
  const g = Engine.geo(9, 6);
  assert.strictEqual(g.cap[0], 2); assert.strictEqual(g.cap[5], 2); assert.strictEqual(g.cap[3], 3);
  assert.strictEqual(g.cap[6 * 4 + 2], 4); assert.strictEqual(g.cap[g.N - 1], 2);
});
test('placing below critical mass does not explode, turn advances', () => {
  const s = Engine.create(9, 6, 2);
  assert.strictEqual(Engine.move(s, 0), 0);
  assert.strictEqual(s.cnt[0], 1); assert.strictEqual(s.own[0], 0); assert.strictEqual(s.cur, 1);
});
test('cannot play on an opponent cell', () => {
  const s = Engine.create(9, 6, 2); Engine.move(s, 0);
  assert.strictEqual(Engine.legal(s, 0), false); assert.strictEqual(Engine.move(s, 0), -1);
});
test('corner explosion spreads to neighbours and empties the cell', () => {
  const s = Engine.create(9, 6, 2);
  Engine.move(s, 0); Engine.move(s, 35); Engine.move(s, 0);
  assert.strictEqual(s.cnt[0], 0); assert.strictEqual(s.own[0], -1);
  assert.strictEqual(s.cnt[1], 1); assert.strictEqual(s.cnt[6], 1);
  assert.strictEqual(s.own[1], 0); assert.strictEqual(s.own[6], 0);
});
test('explosion converts enemy orbs', () => {
  const s = Engine.create(9, 6, 3);
  Engine.move(s, 0); Engine.move(s, 1); Engine.move(s, 40); Engine.move(s, 0);
  assert.strictEqual(s.own[1], 0); assert.strictEqual(s.cnt[1], 2);
});
test('no win until everyone has moved', () => {
  const s = Engine.create(5, 4, 2);
  Engine.move(s, 0); assert.strictEqual(s.win, -1); assert.strictEqual(s.over, false);
});
test('win when every opponent orb is captured', () => {
  const s = Engine.create(5, 4, 2);
  Engine.move(s, 0); Engine.move(s, 1); Engine.move(s, 0);
  assert.strictEqual(s.win, 0); assert.strictEqual(s.over, true);
});
test('forfeit clears orbs, passes the turn and can end the game', () => {
  const s = Engine.create(9, 6, 3);
  Engine.move(s, 0); Engine.move(s, 10); Engine.move(s, 20);
  assert.ok(Engine.forfeit(s, 0)); assert.strictEqual(s.cnt[0], 0); assert.strictEqual(s.alive[0], false);
  assert.strictEqual(s.cur, 1);
  Engine.forfeit(s, 2); assert.strictEqual(s.win, 1); assert.strictEqual(s.over, true);
});
test('create() honours gone players (rematch after someone left)', () => {
  const s = Engine.create(9, 6, 3, [0]);
  assert.strictEqual(s.alive[0], false); assert.strictEqual(s.cur, 1); assert.strictEqual(s.over, false);
});
test('create() with only one player left is already over, with that player as winner', () => {
  const s = Engine.create(9, 6, 3, [0, 2]);
  assert.strictEqual(s.win, 1); assert.strictEqual(s.over, true); assert.strictEqual(Engine.legal(s, 0), false);
  assert.strictEqual(Engine.move(s, 0), -1);
});
test('create() with nobody left is over (no winner) and does not hang', () => {
  const s = Engine.create(9, 6, 2, [0, 1]);
  assert.strictEqual(s.over, true); assert.strictEqual(s.win, -1);
});
test('last alive player forfeiting ends the game instead of hanging', () => {
  const s = Engine.create(9, 6, 2);
  Engine.move(s, 0); Engine.move(s, 10);
  assert.ok(Engine.forfeit(s, 1)); assert.strictEqual(s.win, 0); assert.strictEqual(s.over, true);
  const t = Engine.create(9, 6, 2); t.alive[1] = false; t.moved[1] = true; // only player 0 alive, not yet 'over'
  assert.ok(Engine.forfeit(t, 0)); assert.strictEqual(t.over, true); assert.strictEqual(t.win, -1);
});
test('advance() terminates when nobody is alive', () => {
  const s = Engine.create(5, 4, 3); s.alive.fill(false);
  assert.strictEqual(Engine.advance(s), false); assert.strictEqual(s.over, true);
});
test('pack/unpack round-trip keeps the hash', () => {
  const s = Engine.create(9, 6, 2); for (let i = 0; i < 8; i++) Engine.move(s, i * 5 % 54);
  assert.strictEqual(Engine.hash(Engine.unpack(JSON.parse(JSON.stringify(Engine.pack(s))))), Engine.hash(s));
});
test('hash changes when the position changes', () => {
  const a = Engine.create(9, 6, 2), b = Engine.clone(a); Engine.move(b, 3);
  assert.notStrictEqual(Engine.hash(a), Engine.hash(b));
});
test('random games: orbs are conserved, games finish, replays are deterministic', () => {
  for (let g = 0; g < 200; g++) {
    const R = 5 + (rnd() * 6 | 0), C = 4 + (rnd() * 5 | 0), n = 2 + (rnd() * 3 | 0);
    const s = Engine.create(R, C, n), t = Engine.create(R, C, n), seq = [];
    let placed = 0;
    for (let k = 0; k < 5000 && !s.over; k++) {
      const ms = []; for (let i = 0; i < R * C; i++) if (Engine.legal(s, i)) ms.push(i);
      const i = ms[rnd() * ms.length | 0];
      assert.ok(Engine.move(s, i) >= 0); seq.push(i); placed++;
      let tot = 0; for (let j = 0; j < s.cnt.length; j++) tot += s.cnt[j];
      assert.strictEqual(tot, placed, 'orbs not conserved');
    }
    assert.ok(s.over, `game ${g} (${R}x${C}, ${n}p) did not finish within the move limit`);
    seq.forEach(i => Engine.move(t, i));
    assert.strictEqual(Engine.hash(s), Engine.hash(t));
  }
});
test('AI: every level returns a legal move', () => {
  const s = Engine.create(9, 6, 3);
  [0, 7, 20, 33, 41].forEach(i => Engine.move(s, i));
  for (const lv of ['easy', 'medium', 'hard', 'hint']) {
    const m = AI.choose(Engine.clone(s), lv, 60);
    assert.ok(m !== null && Engine.legal(s, m), lv + ' -> ' + m);
  }
});
test('AI: hard respects its time budget', () => {
  const s = Engine.create(11, 7, 2); for (let i = 0; i < 12; i++) Engine.move(s, [0, 76, 10, 66, 35, 41, 5, 71, 22, 54, 30, 47][i]);
  const t0 = Date.now(); AI.choose(s, 'hard', 150); const dt = Date.now() - t0;
  assert.ok(dt < 600, 'took ' + dt + 'ms');
});
test('AI: hard (fixed depth 3, seeded) beats a seeded random player in >=5 of 6 games', () => {
  let wins = 0;
  for (let g = 0; g < 6; g++) {
    const s = Engine.create(5, 4, 2), ai = g % 2;
    for (let k = 0; k < 200 && !s.over; k++) {
      let m; if (s.cur === ai) m = AI.choose(s, 'hard', 0, { maxDepth: 3 });
      else { const ms = []; for (let i = 0; i < s.cnt.length; i++) if (Engine.legal(s, i)) ms.push(i); m = ms[rnd() * ms.length | 0]; }
      Engine.move(s, m);
    }
    if (s.win === ai) wins++;
  }
  assert.ok(wins >= 5, 'hard won ' + wins + '/6');
});
test('hash covers non-board state (alive, moved, over, win, cur)', () => {
  const base = Engine.create(9, 6, 3), h0 = Engine.hash(base);
  for (const [k, f] of Object.entries({
    alive: s => { s.alive[1] = false; }, moved: s => { s.moved[2] = true; },
    over: s => { s.over = true; }, win: s => { s.win = 0; }, cur: s => { s.cur = 1; },
  })) { const s = Engine.clone(base); f(s); assert.notStrictEqual(Engine.hash(s), h0, k + ' not in hash'); }
});

// ---- v3: decay timers and powers
const D = (n = 2, decay = 2) => Engine.create(9, 6, n, [], { decay, powers: true });
test('decay: counts only the owner\'s turns, and bursts after their move', () => {
  const s = D(2, 3); Engine.move(s, 0);                 // corner with 1 orb is loaded
  assert.strictEqual(s.timer[0], 3);
  for (const [mine, theirs, left] of [[20, 30, 2], [22, 32, 1]]) {
    Engine.move(s, theirs); assert.strictEqual(s.timer[0], left + 1, 'the opponent\'s turn does not count');
    Engine.move(s, mine); assert.strictEqual(s.timer[0], left);
  }
  Engine.move(s, 34); assert.strictEqual(s.cnt[0], 1);
  Engine.move(s, 24);                                   // third own turn: the move lands, then the atom bursts
  assert.strictEqual(s.cnt[24], 1); assert.strictEqual(s.cnt[0], 0); assert.strictEqual(s.own[1], 0); assert.strictEqual(s.own[6], 0);
});
test('decay: off by default, nothing gets a timer', () => {
  const s = Engine.create(9, 6, 2); Engine.move(s, 0); Engine.move(s, 30); Engine.move(s, 32);
  assert.strictEqual(s.cnt[0], 1); assert.ok(s.timer.every(t => t === -1));
});
test('decay: captures enemies and can win the game', () => {
  const s = Engine.create(9, 6, 2, [], { decay: 2 }); [0, 1, 40, 1, 42].forEach(m => Engine.move(s, m));
  assert.strictEqual(s.own[1], 0); assert.strictEqual(s.win, 0); assert.strictEqual(s.over, true);
});
test('powers: a charge every 5 placements, at most 2', () => {
  const s = D(2, 0), a = [20, 22, 24, 26, 20, 22, 24, 26, 32, 34, 20, 22, 24, 26, 32], b = [2, 3, 8, 9, 14, 2, 3, 8, 9, 14, 38, 39, 44, 45, 50];
  const seen = []; for (let k = 0; k < 15; k++) { Engine.move(s, a[k]); seen.push(s.ch[0]); Engine.move(s, b[k]); }
  assert.strictEqual(seen[3], 0); assert.strictEqual(seen[4], 1); assert.strictEqual(seen[9], 2); assert.strictEqual(Math.max(...seen), 2);
});
test('powers: Beam fires your own cell, Graphite drains a cell, both cost a charge', () => {
  const N = 54, s = D(2, 4); Engine.move(s, 20); Engine.move(s, 40); Engine.move(s, 20);
  assert.strictEqual(Engine.legal(s, N + 40), false, 'no charge, no power');
  s.ch[1] = 2; assert.strictEqual(Engine.legal(s, N + 20), false, 'not your cell');
  Engine.move(s, 2 * N + 20); assert.strictEqual(s.cnt[20], 1); assert.strictEqual(s.own[20], 0); assert.strictEqual(s.ch[1], 1);
  Engine.move(s, 0); Engine.move(s, N + 40);
  assert.strictEqual(s.cnt[40], 0); assert.strictEqual(s.own[34], 1); assert.strictEqual(s.ch[1], 0);
});
test('powers: off means power moves are illegal', () => {
  const s = Engine.create(9, 6, 2); Engine.move(s, 0); s.ch[1] = 1; assert.strictEqual(Engine.legal(s, 54), false);
});
test('v3 random games finish, replay identically and survive pack/unpack mid-game', () => {
  for (let g = 0; g < 300; g++) {
    const R = 5 + (rnd() * 6 | 0), C = 4 + (rnd() * 5 | 0), n = 2 + (rnd() * 7 | 0), rules = { decay: 2 + (rnd() * 5 | 0), powers: true };
    const s = Engine.create(R, C, n, [], rules), seq = [];
    let t = Engine.create(R, C, n, [], rules);
    for (let k = 0; k < 5000 && !s.over; k++) {
      const ms = []; for (let m = 0; m < 3 * R * C; m++) if (Engine.legal(s, m)) ms.push(m);
      assert.ok(ms.length, 'live player with no move');
      const m = ms[rnd() * ms.length | 0]; assert.ok(Engine.move(s, m) >= 0); seq.push(m);
      Engine.move(t, m); if (k % 7 === 0) t = Engine.unpack(JSON.parse(JSON.stringify(Engine.pack(t))));
      assert.strictEqual(Engine.hash(t), Engine.hash(s));
    }
    assert.ok(s.over, `game ${g} (${R}x${C}, ${n}p, decay ${rules.decay}) did not finish`);
  }
});
test('v3 AI: every level returns a legal move with charges in hand', () => {
  const s = D(3, 3); [0, 7, 20, 33, 41, 12].forEach(i => Engine.move(s, i)); s.ch.fill(2);
  for (const lv of ['easy', 'medium', 'hard', 'hint']) {
    const m = AI.choose(Engine.clone(s), lv, 60); assert.ok(m !== null && Engine.legal(s, m), lv + ' -> ' + m);
  }
});

test('atom kinds: cells record their kind, it travels with the split, and undesigned kinds say so', () => {
  const s = Engine.create(9, 6, 2); Engine.move(s, 0); Engine.move(s, 40); Engine.move(s, 0);
  assert.strictEqual(Engine.cap(s, 0), 2); assert.strictEqual(s.atom[1], 0);
  s.atom[20] = 1; s.cnt[20] = 1; s.own[20] = 0;
  assert.throws(() => Engine.cap(s, 20), /unimplemented: atom kind 1/);
  const u = Engine.unpack(JSON.parse(JSON.stringify(Engine.pack(s)))); assert.strictEqual(u.atom[20], 1); assert.strictEqual(Engine.hash(u), Engine.hash(s));
});

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
