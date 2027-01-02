// Run: node slop/atomic-decay/tests/engine.test.js  (loads the engine straight out of index.html)
const fs=require('fs'),path=require('path'),A=require('assert');
const src=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8').match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const {makeBoard,Engine,RULES,SIZES,fit,ALLOYS}=new Function(src+';return{makeBoard,Engine,RULES,SIZES,fit,ALLOYS}')();
A.equal(RULES.pressAt,0);
const STD={...RULES};
RULES.plasmaAbove=30;
A.equal(RULES.laserFrom,3);{const F=Engine(makeBoard('sq',null,{laser:true})).fresh(2);A.deepEqual(F.lw,[3,3]);A.deepEqual(Engine(makeBoard('sq',null,{laser:false})).fresh(2).lw,[0,0]);}RULES.laserFrom=0; // the other checks fire at once
const B=makeBoard('sq'),G=Engine(B),put=(S,i,o,n)=>Object.assign(S.c[i],{o,n}),mk=()=>{const S=G.fresh(2);S.moved=[3,3];S.ch=[[1,1,0,1],[1,1,0,1]];put(S,0,1,1);put(S,29,0,1);return S;},run=(S,t,i)=>{const m=t==='wall'?{t,e:i,d:1}:t==='laser'?{t,i,d:1}:{t,i};A(G.legal(S,m),t+' legal');return G.play(S,m);},go=(S,t,i)=>run(S,t,i).S,N=(S,l)=>l.map(i=>S.c[i].n);
// boards: right number of cells and sides, neighbours both ways, each board connected
for(const[t,n,q]of[['sq',30,4],['hex',30,6],['tri',33,3],['pent',30,5]]){const b=makeBoard(t);A.equal(b.N,n);A.equal(Math.max(...b.nb.map(l=>l.length)),q,t);A(b.nb.every((l,i)=>l.length&&new Set(l).size===l.length&&l.every(j=>b.nb[j].includes(i))));const seen=[0];for(const i of seen)for(const j of b.nb[i])if(!seen.includes(j))seen.push(j);A.equal(seen.length,n);}
// every board is a full rectangle, and a cell needs exactly as many particles as it has sides shared with other cells
const area=p=>Math.abs(p.reduce((s,[x,y],i)=>{const[a,b]=p[(i+1)%p.length];return s+x*b-a*y;},0)/2);
// every size of every shape: equal sides, none cut at the rim, at least two neighbours, all connected
for(const ty in SIZES){const Z=SIZES[ty];for(let c=Z.c[0];c<=Z.c[1];c+=Z.c[2])for(let r=Z.r[0];r<=Z.r[1];r+=Z.r[2]){if(''+fit(ty,[c,r])!==''+[c,r])continue;const b=makeBoard(ty,[c,r]),g=Engine(b),F=g.fresh(2),id=ty+' '+c+'x'+r,corners={sq:[4],hex:[6],tri:[3],pent:[5]}[ty];
  const sides=b.poly.flatMap(p=>p.map(([x,y],k)=>{const[u,v]=p[(k+1)%p.length];return Math.hypot(u-x,v-y);}));A(Math.max(...sides)-Math.min(...sides)<.01,id+' equal sides');
  b.poly.forEach((p,i)=>{A(corners.includes(p.length),id+' corners '+i);A(b.nb[i].length>=(ty==='tri'?1:2)&&b.nb[i].length<=p.length,id+' neighbours '+i);A.equal(g.need(F,i),b.nb[i].length);b.poly.forEach((q,j)=>{const shared=p.filter(a=>q.some(z=>Math.hypot(a[0]-z[0],a[1]-z[1])<.01)).length;A(j<=i||(shared===2)===b.nb[i].includes(j),id+' adjacency '+i+' '+j);});});
  const seen=[0];for(const i of seen)for(const j of b.nb[i])if(!seen.includes(j))seen.push(j);A.equal(seen.length,b.N,id+' connected');}}
// alloys: every mix that can cover a floor, in every size: the right shapes, near-equal sides, two neighbours or more, one piece, half-turn symmetric
const MIXES=Object.keys(ALLOYS).filter(m=>!ALLOYS[m].raw),SPECIAL=Object.keys(ALLOYS).filter(m=>ALLOYS[m].raw);A.equal(MIXES.length,53);A(![67,68,78,678].some(m=>ALLOYS[m]));
for(const m of MIXES)for(const z of ALLOYS[m].z){const b=makeBoard('mix',[z[6],+m]),id='alloy '+m+' '+z[6],F=Engine(b).fresh(2);A.equal(b.N,z[6],id);A.equal([...new Set(b.poly.map(p=>p.length))].sort().join(''),m,id+' shapes');
  b.poly.forEach((p,i)=>{A(b.nb[i].length>1&&new Set(b.nb[i]).size===b.nb[i].length&&b.nb[i].length<=p.length,id+' neighbours '+i);A.equal(Engine(b).need(F,i),b.nb[i].length);p.forEach((a,k)=>{const c=p[(k+1)%p.length],l=Math.hypot(a[0]-c[0],a[1]-c[1])/60;A(l>.8&&l<1.2,id+' side '+l);});A(b.pos.some(q=>Math.hypot(q.x+b.pos[i].x-b.W,q.y+b.pos[i].y-b.H)<1),id+' symmetric');
    b.poly.forEach((q,j)=>{if(j<=i)return;const shared=p.filter(a=>q.some(v=>Math.hypot(a[0]-v[0],a[1]-v[1])<1)).length;A.equal(shared===2,b.nb[i].includes(j),id+' adjacency '+i+' '+j);});});
  const seen=[0];for(const i of seen)for(const j of b.nb[i])if(!seen.includes(j))seen.push(j);A.equal(seen.length,b.N,id+' connected');}
// special alloys: the drawn cell count, two neighbours or more, each neighbour both ways, one piece
A.equal(SPECIAL.length,21);let layouts=0;for(const m of SPECIAL)for(const z of ALLOYS[m].z){layouts++;const b=makeBoard('mix',[z[6],+m]),id=ALLOYS[m].name+' '+z[6];A.deepEqual(fit('mix',[z[6],+m]),[z[6],+m]);A.equal(b.N,z[6],id);
  b.nb.forEach((l,i)=>A(l.length>1&&new Set(l).size===l.length&&l.every(j=>b.nb[j].includes(i)),id+' neighbours '+i));const seen=[0];for(const i of seen)for(const j of b.nb[i])if(!seen.includes(j))seen.push(j);A.equal(seen.length,b.N,id+' connected');}
A.equal(layouts,29);
A.deepEqual(fit('mix',[21.4,'678']),[21,45678],'an unknown mix falls back');A.deepEqual(fit('mix',['x','constructor']),fit('mix'));
for(const[n,m]of[[21,45678],[27,345678],[46,48]])for(const hard of[false,true]){const b=makeBoard('mix',[n,m],{laser:hard,rod:hard,hard}),g=Engine(b);let S=g.fresh(2),k=0;while(S.win<0&&k++<900)S=g.play(S,g.bot(S)).S;A(S.win>=0,'alloy game ends '+n+' '+m+' '+hard);}
// plasma depth: the corner may have two layers round it; with a third it returns. A whole board of plasma can't happen.
{const near=n=>{const F=G.fresh(2);for(let i=0;i<30;i++)if((i/5|0)+i%5<=n)F.c[i].m=5;return F;};let F=near(2);G.limit(F);A.equal(F.c[0].m,5);F=near(3);G.limit(F);A.equal(F.c[0].m,0);A.equal(F.c[1].m,5);F=near(99);G.limit(F);A(F.c.some(c=>!c.m));}
let S=mk();A.deepEqual([12,2,0].map(i=>G.need(S,i)),[4,3,2]);
put(S,12,0,3);let T=go(S,'place',12);A.deepEqual(N(T,[7,13,17,11,12]),[1,1,1,1,0]);A.equal(T.c[12].m,0,'cool reactor: no plasma');
// pressure: activated atoms plus the heat left in plasma, out of every cell; plasma strictly above the line, never from the split that starts a chain
S=mk();G.press(S);A.equal(S.heat,200/30,'two activated corners of 30 cells');put(S,1,0,1);G.press(S);A.equal(S.heat,200/30,'an atom two short adds nothing');put(S,1,0,2);G.press(S);A.equal(S.heat,10);const L=G.life();S.c[20].m=S.c[21].m=L-1;G.press(S);A(Math.abs(S.heat-(3+2*(L-1)/L)/30*100)<1e-9,'fresh plasma keeps the share of cooling still ahead');S.c[20].m=0;S.c[21].m=1;G.press(S);A(Math.abs(S.heat-(3+1/L)/30*100)<1e-9,'and fades to nothing as it cools');
S=G.fresh(2);S.moved=[3,3];put(S,12,0,3);put(S,13,1,3);put(S,29,1,1);G.press(S);const pr=S.heat;A.equal(pr,10);RULES.plasmaAbove=pr;T=G.play(S,{t:'place',i:12}).S;A.equal(T.c[13].m,0,'at the line is not above it');RULES.plasmaAbove=3;T=G.play(S,{t:'place',i:12}).S;A(T.c[13].m>0,'the second split melts');A.equal(T.c[12].m,0,'the first split is aimed: no plasma');RULES.plasmaAbove=30;A(T.c.every(c=>!(c.m&&c.n)));
// activation: nothing happens by itself before it; then two own turns, bursting on the third, before or after playing
for(const after of[0,1]){RULES.decayTurns=4;RULES.decayAfter=after;S=G.fresh(2);S.moved=[3,3];put(S,12,0,2);put(S,22,0,1);put(S,29,1,1);S.c[29].n=0;S.c[29].o=-1;put(S,4,1,1);S.c[4].n=0;S.c[4].o=-1;put(S,27,1,1);let R=G.play(S,{t:'place',i:12}),own=0,log=[];
  const mine=[5,15,2],his=[19,9,28];A(!R.fr.some(f=>f.decay>=0));for(let q=0;q<3;q++){R=G.play(R.S,{t:'place',i:his[q]});if(R.fr.some(f=>f.decay===0))log.push('before'+(q+1));if(log.length)break;R=G.play(R.S,{t:'place',i:mine[q]});if(R.fr.some(f=>f.decay===0))log.push('after'+(q+1));}
  A.deepEqual(log,[after?'after2':'before3']);}RULES.decayAfter=0;RULES.decayTurns=4;
S=mk();put(S,12,0,1);T=S;T=G.play(T,{t:'place',i:22}).S;for(let q=0;q<2;q++)T=G.play(T,{t:'place',i:T.cur?4:20}).S;A.equal(T.c[12].n,1);A.equal(T.c[12].t,-1);
// later ideas work when switched on
RULES.rodMelts=5;S=mk();S.w[3]=1;S.heat=60;A(!G.legal(S,{t:'wall',e:B.eid['0_1'],d:1}));put(S,1,0,2);G.press(S);A.equal(S.w[3],0);RULES.rodMelts=0;
// stocks for the whole game: nothing is ever earned
{const F=G.fresh(2);A.deepEqual(F.ch,[[2,2,0,0],[2,2,0,0]]);F.moved=[3,3];put(F,12,0,3);put(F,29,1,1);const R=G.play(F,{t:'place',i:12}).S;A.deepEqual(R.ch,F.ch,'a burst earns nothing');}
// the extinguisher is earned by a tap that sets off 3 or more splits, and no more than 2 are held
{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,3);put(F,13,0,3);put(F,11,0,3);put(F,29,1,1);let R=G.play(F,{t:'place',i:12}).S;A.equal(R.ch[0][2],1,'a chain earns one');F.ch[0][2]=2;A.equal(G.play(F,{t:'place',i:12}).S.ch[0][2],2,'never more than two');}
{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,1);put(F,22,1,2);put(F,29,1,1);let R=G.play(F,{t:'laser',i:12,d:1}).S;A.equal(R.ch[0][0],1,'one charge off the battery');put(R,0,0,1);R.used=false;R=G.play({...R,cur:0},{t:'laser',i:22,d:-1}).S;A.equal(R.ch[0][0],0,'the De-energizer spends the same battery');R.used=false;R.cur=0;put(R,4,0,2);A(!G.legal(R,{t:'laser',i:4,d:1}));A(!G.legal(R,{t:'laser',i:4,d:-1}),'flat battery');}
// Energizer: bursts any atom outright, whatever it holds, in its own colour, and leaves plasma; never on an empty cell
const zap=(i,d=1)=>({t:'laser',i,d});
S=mk();A(!G.legal(S,zap(12)));put(S,12,0,1);T=go(S,'laser',12);A.equal(T.cur,1,'firing is the whole turn');A.equal(T.c[12].m,RULES.plasmaTurns-1);A.equal(T.c[7].o,0);
{const F=mk();F.c[29].n=0;put(F,12,1,1);A(!G.legal(F,{t:'laser',i:12,d:1}),'no laser before you have an atom');}
{const F=mk();put(F,12,1,1);const R=G.play(F,zap(12)).S;A.equal(R.cur,1);A(R.c[12].m>0);A.deepEqual([7,11,13,17].map(i=>[R.c[i].o,R.c[i].n]),[[1,1],[1,1],[1,1],[1,1]],'an enemy atom bursts as theirs');A.equal(R.ch[0][0],0);}
// De-energizer: annihilates any atom, no split, leaves plasma; a single too
{const F=mk();put(F,12,1,3);put(F,29,0,1);F.c[12].t=2;const R=G.play(F,zap(12,-1)).S;A.deepEqual([R.c[12].o,R.c[12].n,R.c[12].t],[-1,0,-1]);A(R.c[12].m>0);A.deepEqual([7,11,13,17].map(i=>R.c[i].n),[0,0,0,0]);
  const one=mk();put(one,0,1,1);put(one,29,0,1);A(!G.legal(one,zap(0,-1)),'never a player’s last atom');put(one,4,1,1);A(G.legal(one,zap(0,-1)));}
// either laser melts the ice at once; that shot leaves no plasma
for(const d of[1,-1]){const F=mk();put(F,12,1,3);put(F,29,0,1);F.c[12].x=2;F.c[12].xp=1;const R=G.play(F,zap(12,d)).S;A.equal(R.c[12].m,0);A.equal(R.c[12].x,0,'the ice is gone');A.equal(R.c[12].n,0);}
// one power a turn
{const F=mk();put(F,12,0,1);put(F,20,0,2);F.used=true;const R=F;A(!G.legal(R,zap(12)));A(!G.legal(R,{t:'wall',e:B.eid['12_13'],d:1}));}
// rods: reinforce, then remove, anyone's; removing needs a rod
{const F=mk(),e=B.eid['12_13'];put(F,12,1,1);A(!G.legal(F,{t:'wall',e,d:-1}));F.w[e]=1;A(G.legal(F,{t:'wall',e,d:1}));const R=G.play(F,{t:'wall',e,d:1}).S;A.equal(R.r[e],1);A.equal(R.w[e],RULES.rodHard);R.used=false;A(!G.legal(R,{t:'wall',e,d:1}));const U=G.play(R,{t:'wall',e,d:-1}).S;A.equal(U.w[e],0);A.equal(U.r[e],0);}
// extinguisher: one plasma tile, twice a game, never earned
{const F=G.fresh(2);A.equal(F.ch[0][2],0,"none at the start");F.ch[0][2]=2;F.moved=[3,3];put(F,0,0,1);put(F,29,1,1);F.c[12].m=F.c[13].m=F.c[18].m=5;A(!G.legal(F,{t:'ext',i:7}),'empty cell');let R=G.play(F,{t:'ext',i:12}).S;A.equal(R.cur,0);A.equal(R.c[12].m,0);A.equal(R.ch[0][2],1);R.used=false;R=G.play(R,{t:'ext',i:13}).S;R.used=false;A(!G.legal(R,{t:'ext',i:18}));}
S=mk();put(S,12,0,1);T=go(S,'laser',12);A.equal(G.need(T,7),4);RULES.plasmaCloses=1;A.equal(G.need(T,7),3);RULES.plasmaCloses=0;A(!G.legal(T,{t:'place',i:12}));T.c[29].n=0;T.c[29].o=-1;put(T,28,0,1);
let k=0;while(T.c[12].m){T=G.play(T,{t:'place',i:T.cur?4:25}).S;put(T,4,-1,0);put(T,25,-1,0);k++;}A.equal(k,5,'five more turns after the firing one');
S=mk();const e=B.eid['12_13'];A(!G.legal(S,{t:'wall',e}));put(S,12,0,3);T=go(S,'wall',e);A.equal(T.cur,0);T=go(T,'place',12);A.equal(T.c[13].n,0);A.equal(T.w[e],0);A.equal(T.c[7].n,1);
RULES.plasmaCloses=1;S=mk();S.c[1].m=5;put(S,0,-1,0);put(S,15,1,1);A.equal(G.need(S,0),1);T=go(S,'place',0);A.equal(T.c[0].n,0);A.equal(T.c[5].n,1);A.equal(T.c[1].n,0);
S=mk();for(const i of[1,6,10])S.c[i].m=5;A.deepEqual([G.need(S,0),G.need(S,5)],[2,2]);S.cur=1;A(!G.play(S,{t:'place',i:0}).fr.capped);RULES.plasmaCloses=0;
RULES.plasmaBounce=0;
// plasma absorbs: the cell still needs 4, and the particle sent into it is gone
S=mk();S.c[13].m=5;put(S,12,0,3);r=run(S,'place',12);A.deepEqual(N(r.S,[7,13,17,11,12]),[1,0,1,1,0]);A(r.fr.find(f=>f.fl).fl.some(f=>f.b===13&&f.burn));A(!r.fr.some(f=>f.put>=0),'no full atom shown before the split');
// bouncing: the particle comes home; a cell walled in by plasma stops after one split; a cell that melted takes nothing back
RULES.plasmaBounce=1;S=mk();S.c[13].m=5;put(S,12,0,3);r=run(S,'place',12);A.deepEqual(N(r.S,[7,13,17,11,12]),[1,0,1,1,1]);A.equal(r.S.c[12].o,0);S=mk();for(const i of[7,13,17,11])S.c[i].m=5;put(S,12,0,3);r=run(S,'place',12);A.equal(r.S.c[12].n,3);A(!r.fr.capped);S=mk();S.c[13].m=5;put(S,12,0,3);r=run(S,'laser',12);A.equal(r.S.c[12].n,0);A(r.S.c[12].m>0,'a laser burst always melts');
// deflecting: up is 7, right 13, down 17, left 11. Plasma on the right sends it down; a second plasma pushes it on; a rod there takes it
RULES.plasmaBounce=2;S=mk();S.c[13].m=5;put(S,12,0,3);r=run(S,'place',12);A.deepEqual(N(r.S,[7,13,17,11,12]),[1,0,2,1,0]);A.equal(r.fr.find(f=>f.fl).fl.find(f=>f.b===13).c,17);
S=mk();S.c[13].m=S.c[17].m=5;put(S,12,0,3);r=run(S,'place',12);A.deepEqual(N(r.S,[7,11]),[1,3]);
S=mk();S.c[13].m=5;put(S,12,0,3);S.w[B.eid['12_17']]=2;r=run(S,'place',12);A.equal(r.S.c[17].n,0);A.equal(r.S.w[B.eid['12_17']],0);
S=mk();for(const i of[7,17,11,8,18,14])S.c[i].m=5;put(S,12,0,3);put(S,13,0,1);r=run(S,'place',12);A(!r.fr.capped,'a cut-off pair stops');
RULES.plasmaBounce=0;
// late melting: every tile that split goes after the chain, refilled or not
RULES.meltLate=1;RULES.plasmaAbove=-1;S=mk();put(S,12,0,3);put(S,13,1,3);r=run(S,'place',12);const k1=r.fr.findIndex(f=>f.melted&&f.melted.length),k2=r.fr.map(f=>!!(f.hot&&f.hot.length)).lastIndexOf(true);A(k1>k2&&k2>=1);A(r.S.c.every(c=>!(c.m&&c.n)));A(r.S.c[13].m>0);A.equal(r.S.c[12].m,0);A.equal(r.S.late.length,0);RULES.meltLate=0;RULES.plasmaAbove=30;
S=G.fresh(2);for(const i of[6,18,8,16,22,3,10,14])S=G.play(S,{t:'place',i}).S;A.deepEqual(S.ch,[[2,2,0,0],[2,2,0,0]],'turns give nothing');
// a player leaving: their atoms go, the turn moves on, and the last one standing wins
{const F=G.fresh(3);F.moved=[3,3,3];put(F,0,0,1);put(F,14,1,1);put(F,29,2,1);let T=G.play(F,{t:'quit',p:0}).S;A(T.out[0]);A.equal(T.c[0].n,0);A.equal(T.cur,1);A.equal(T.win,-1);T=G.play(T,{t:'quit',p:2}).S;A.equal(T.win,1);}
// extinguisher on an atom: only a pulsing one; it freezes. No extra room, the countdown stops for 3 of its owner's turns, then carries on
{const F=G.fresh(2);F.ch[0][2]=2;F.moved=[3,3];put(F,12,0,3);F.c[12].t=2;put(F,29,1,1);A(!G.legal(F,{t:'ext',i:6}),'empty');let R=G.play(F,{t:'ext',i:12}).S;A.deepEqual([R.c[12].x,R.c[12].t,G.need(R,12),R.cur,R.ch[0][2]],[3,2,4,0,1]);A(G.active(R,12));A(!G.legal(R,{t:'ext',i:12}));
  for(let q=0;q<3;q++){R=G.play(R,{t:'place',i:0}).S;R=G.play(R,{t:'place',i:28}).S;A.equal(R.c[12].t,2,'frozen');put(R,0,0,0);R.c[0].o=-1;put(R,28,1,0);R.c[28].o=-1;}
  A.equal(R.c[12].x,0);R=G.play(R,{t:'place',i:2}).S;R=G.play(R,{t:'place',i:26}).S;A.equal(R.c[12].t,1,'carries on from where it stood');
  const Z=G.play(G.play(F,{t:'ext',i:12}).S,{t:'place',i:12});A(Z.fr.some(f=>f.hot&&f.hot.includes(12)),'a particle still splits it');A.equal(Z.S.c[12].x,3,'the frost stays');}
// a single can be frozen; a split on a frozen cell leaves no plasma
{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,3);put(F,13,1,3);put(F,29,1,1);F.c[13].x=2;F.c[13].xp=0;RULES.plasmaAbove=-1;const R=G.play(F,{t:'place',i:12}).S;RULES.plasmaAbove=40;A.equal(R.c[13].m,0);A.equal(R.c[13].x,2);
  const one=G.fresh(2);one.ch[0][2]=1;one.moved=[3,3];put(one,0,0,1);put(one,29,1,1);A(G.legal(one,{t:'ext',i:0}));}
// ice and countdown are separate clocks: an atom that activates with 1 turn of ice left waits 1 turn, no more
{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,3);put(F,29,1,1);F.c[12].x=1;F.c[12].xp=0;
  const count=S0=>{let S=S0,n=0;while(S.c[12].n&&n<12){const P=G.play(S,{t:'place',i:S.cur?28:0});S=P.S;for(const i of[0,28]){put(S,i,i?1:0,0);S.c[i].o=-1;}if(S.cur===0)n++;}return n;};
  const plain=JSON.parse(JSON.stringify(F));plain.c[12].x=0;A.equal(count(F),count(plain)+1);
  const three=JSON.parse(JSON.stringify(F));three.c[12].x=3;A.equal(count(three),count(plain)+3);}
// a frozen atom splits at its normal count, and the ice stays behind on the empty cell, which can't be sprayed again
{const F=G.fresh(2);F.ch[0][2]=2;F.moved=[3,3];put(F,12,0,3);put(F,29,1,1);let R=G.play(G.play(F,{t:'ext',i:12}).S,{t:'place',i:12}).S;A.equal(R.c[12].n,0);A.equal(R.c[12].x,3);R.used=false;R.cur=0;A(!G.legal(R,{t:'ext',i:12}),'empty');}
// an Energizer breaks a plain rod and flies on, frozen or not
for(const x of[0,2]){const F=mk(),e=B.eid['12_13'];put(F,12,1,1);put(F,29,0,1);F.w[e]=1;F.c[12].x=x;F.c[12].xp=1;const R=G.play(F,zap(12)).S;A.equal(R.w[e],0);A.equal(R.c[13].n,1,'frozen '+x);A.equal(R.c[12].m>0,!x);}
// the De-energizer takes the wire with the atom
{const K=Engine(makeBoard('sq',null,{link:true,laser:true})),F=K.fresh(2);F.moved=[3,3];F.ch=[[1,1,0,1],[1,1,0,1]];put(F,12,0,1);put(F,20,0,1);put(F,29,1,1);F.links=[{a:12,b:20,o:0}];A.deepEqual(K.play(F,{t:'laser',i:12,d:-1}).S.links,[]);}
// tips: left out of the triangle unless the developer option adds them
{const all=makeBoard('tri',null,{tips:true}).N;A.equal(makeBoard('tri').N,all-3);A(makeBoard('tri').nb.every(n=>n.length>1));A(makeBoard('tri',null,{tips:true}).nb.some(n=>n.length===1));}
// an enemy's frozen atom loses exactly the same turns
{const F=G.fresh(2);F.ch[0][2]=2;F.moved=[3,3];put(F,12,1,3);F.c[12].t=1;put(F,29,0,1);let R=G.play(F,{t:'ext',i:12}).S;
  for(let q=0;q<3;q++){const P=G.play(R,{t:'place',i:0});A(!P.fr.some(f=>f.hot&&f.hot.includes(12)),'frozen on their turn '+q);R=G.play(P.S,{t:'place',i:28}).S;put(R,0,0,0);R.c[0].o=-1;put(R,28,1,0);R.c[28].o=-1;}
  A(G.play(R,{t:'place',i:0}).fr.some(f=>f.hot&&f.hot.includes(12)),'its fourth turn: the countdown ends');}
// untested beta: off unless asked for. Fuse goes off at the start of the chosen turn; a wired partner gets a particle
{const F=G.fresh(2);F.moved=[3,3];F.fz=[1,1];F.lk=[1,1];put(F,12,0,3);put(F,29,1,1);A(!G.legal(F,{t:'fuse',i:12,k:1}));A(!G.legal(F,{t:'link',i:12}));}
{const K=Engine(makeBoard('sq',null,{fuse:true,link:true})),F=K.fresh(2);F.moved=[3,3];F.fz=[1,0];put(F,12,0,3);put(F,29,1,1);let R=K.play(F,{t:'fuse',i:12,k:1}).S;A.equal(R.c[12].t,1);A(!K.legal(R,{t:'fuse',i:12,k:1}),'one power');R=K.play(R,{t:'place',i:0}).S;const P=K.play(R,{t:'place',i:28});A(P.fr.some(f=>f.hot&&f.hot.includes(12)));}
{const K=Engine(makeBoard('sq',null,{link:true})),F=K.fresh(2);F.moved=[3,3];F.lk=[1,0];put(F,0,0,1);put(F,24,0,1);put(F,29,1,1);let R=K.play(F,{t:'link',i:0,j:24}).S;A.equal(R.links.length,1);R=K.play(R,{t:'place',i:0}).S;A.equal(R.links.length,0);A.equal(R.c[24].n,2);}
// atom kinds: every cell records one; a kind nobody has designed says so
{const F=G.fresh(2);A.equal(F.c[0].k,0);F.c[0].k=1;A.throws(()=>G.need(F,0),/unimplemented: atom kind 1/);A(!G.legal(F,{t:'nonsense',i:3}));}
Object.assign(RULES,STD);RULES.laserFrom=0;
// whole games between bots finish on every board, and replaying the moves through JSON gives the same state (that is what online relies on)
for(const t of['sq','hex','tri','pent'])for(const P of[2,4]){const b=makeBoard(t),g=Engine(b),h=Engine(makeBoard(t));let S=g.fresh(P),R=h.fresh(P),k=0;
  while(S.win<0&&k++<3000){const m=g.bot(S);A(m&&g.legal(S,m),t+' bot move');S=g.play(S,m,true).S;R=h.play(R,JSON.parse(JSON.stringify(m))).S;if(k%9===0)R=JSON.parse(JSON.stringify(R));A.equal(JSON.stringify(R),JSON.stringify(S),t+' replay at move '+k);}
  A(S.win>=0,t+' with '+P+' players did not finish');}
// graphite takes the neighbour behind it out of the pressure
// every tile plasma: nobody wins
{const F=G.fresh(2);F.moved=[3,3];F.c.forEach((c,i)=>c.m=i===12?0:3);put(F,12,0,3);F.ch[0]=[1,0,0,0];const T=G.play(F,{t:'laser',i:12,d:1}).S;A.equal(T.win,2);A(T.out.every(Boolean));}
// when pressure is checked: before the tap, live, or after the chain
{const run=at=>{RULES.pressAt=at;RULES.plasmaAbove=8;const F=G.fresh(2);F.moved=[3,3];put(F,12,0,3);put(F,13,1,1);put(F,29,1,1);G.press(F);A(F.heat<8);return G.play(F,{t:'place',i:12}).S.c[12].m;};A.equal(run(0),0,'calm before the tap: nothing melts');RULES.pressAt=0;RULES.plasmaAbove=30;}
// a melted tile is playable again on the 8th turn after the one that melted it
{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,1);put(F,29,1,1);F.ch[0]=[1,0,0,0];let T=G.play(F,{t:'laser',i:12,d:1}).S,turns=0;const free=[4,25];while(T.c[12].m){const i=T.cur?free[1]:free[0];T=G.play(T,{t:'place',i}).S;T.c[i].n=0;T.c[i].o=-1;turns++;}A.equal(turns,5);}
RULES.pressAt=0;
// turn end: the pressure left when the chain is over decides, and the gauge shows the board as it now stands
{RULES.pressAt=2;const mk2=()=>{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,3);put(F,13,1,3);put(F,29,1,1);put(F,24,1,1);put(F,28,1,2);G.press(F);return F;};
  RULES.plasmaAbove=100;let R=G.play(mk2(),{t:'place',i:12});const end=R.S.heat;A(end>0);A.equal(R.S.c[13].m,0);
  RULES.plasmaAbove=end-1;R=G.play(mk2(),{t:'place',i:12});A(R.S.c[13].m>0,'above the line at turn end: the burst tile melts');const now=R.S.heat,F=JSON.parse(JSON.stringify(R.S));G.press(F);A.equal(F.heat,now);RULES.plasmaAbove=30;RULES.pressAt=0;}
// above the lock line: no graphite; the laser only if the option says so
{const F=G.fresh(2);F.moved=[3,3];F.ch=[[1,1,0,1],[1,1,0,1]];put(F,0,0,1);F.heat=80;A(!G.legal(F,{t:'wall',e:B.eid['12_13'],d:1}));put(F,12,0,1);A(G.legal(F,{t:'laser',i:0,d:1}));RULES.lockLaser=1;A(!G.legal(F,{t:'laser',i:0,d:1}));RULES.lockLaser=0;F.heat=75;A(G.legal(F,{t:'wall',e:B.eid['12_13'],d:1}));}
// the gauge holds still through a chain, and every tile that splits while it reads high melts
for(const t of['sq','hex','tri','pent']){const g=Engine(makeBoard(t));let hot=0;for(let n=0;n<8;n++){let S=g.fresh(2),k=0;while(S.win<0&&k++<400){const R=g.play(S,g.bot(S));let gauge=S.heat,begun=R.fr.some(f=>f.fx==='laser');
  for(const f of R.fr){if(f.fl&&f.hot.length){A.equal(f.mid.heat,gauge,t+' gauge moved mid-chain');A.equal(f.post.heat,gauge);if(begun&&gauge>g.above()){hot++;A(f.hot.every(i=>f.melted.includes(i)||f.post.c[i].x),t+' a split tile stayed');}begun=true;}else if(!f.fl&&f.post){gauge=f.post.heat;if(!f.put&&f.put!==0&&f.decay===undefined&&!f.fx)begun=false;}}S=R.S;}}A(hot>0);}
A.deepEqual(fit('pent',[99,5]),[7,5]);A.deepEqual(fit('tri',['x',null]),[6,0]);A.deepEqual(fit('tri',[5,2]),[5,0]);
// seven bots at once: eight players take turns and the game ends
{const g=Engine(makeBoard('hex',[4,4]));let S=g.fresh(8),k=0;while(S.win<0&&k++<4000)S=g.play(S,g.bot(S),true).S;A(S.win>=0,'eight-player game ends ('+k+' moves)');}
// the optional wait (off by default): 5 of the player's own moves; the other player's laser is untouched
{RULES.laserWait=5;const F=G.fresh(2);F.moved=[3,3];F.ch=[[1,0,0,0],[1,0,0,0]];put(F,0,0,1);put(F,29,1,1);let T=G.play(F,{t:'laser',i:0,d:1}).S;A.equal(T.lw[0],4);A.equal(T.lw[1],0);T.cur=0;const can=S=>G.legal(S,{t:'laser',i:S.c.findIndex(c=>c.n&&c.o===S.cur),d:1});
  for(let k=1;k<=4;k++){for(const p of[0,1]){A.equal(T.cur,p);if(p===0){T.ch[0][0]=1;A(!can(T),'locked on own move '+k);}const i=T.c.findIndex((c,i)=>!c.m&&!c.n&&i>6&&i<24);T=G.play(T,{t:'place',i}).S;T.c[i].n=0;T.c[i].o=-1;T.c.forEach(c=>c.m=0);if(!T.c.some(c=>c.n&&c.o===p))put(T,p?29:0,p,1);}}
  T.ch[0][0]=1;A.equal(T.lw[0],0);A(can(T),'free again after 5 turns, counting the firing one');RULES.laserWait=0;}
// N = the owner's turns to use an activated atom: left unused, it bursts before their next one
for(const N of[1,4]){RULES.decayTurns=N+2;/* a square shows 2 under the setting */const F=G.fresh(2);F.moved=[3,3];put(F,12,0,2);put(F,29,1,1);let R=G.play(F,{t:'place',i:12}),used=0;const mine=[0,4,25,21,2],his=[29,28,19,9,24];
  for(let q=0;q<6;q++){R=G.play(R.S,{t:'place',i:his[q%5]});if(R.fr.some(f=>f.decay===0))break;used++;R=G.play(R.S,{t:'place',i:mine[q%5]});}A.equal(used,N,'turns to use it at '+N);}RULES.decayTurns=4;
// control rods: any wall, rim and neighbours included, unless it would cut the board in two
{const id=(a,b)=>B.eid[a+'_'+b],F=G.fresh(2);F.moved=[3,3];put(F,0,0,1);put(F,29,1,1);A(G.fits(F,id(0,1)),'rim');F.w[id(0,1)]=1;A(!G.fits(F,id(0,5)),'would wall in the corner');A(G.fits(F,id(1,2)));F.w.fill(0);for(let c=0;c<4;c++)F.w[id(10+c,15+c)]=1;A(!G.fits(F,id(14,19)),'a wall right across the board');F.c[14].m=F.c[19].m=5;A(!G.fits(F,id(14,19)),'plasma counts as open');}
// placing uses a rod; reinforcing and removing take the whole move; removing a plain rod, anyone's, gives one
{const id=B.eid['12_13'],F=G.fresh(2);F.moved=[3,3];put(F,12,0,1);put(F,29,1,1);let T=go(F,'wall',id);A.deepEqual([T.cur,T.ch[0][1],T.w[id]],[0,1,1]);A(!G.legal(T,{t:'wall',e:id,d:-1}),'one power a turn');T=go(T,'place',0);
  const U=G.play(T,{t:'wall',e:id,d:-1}).S;A.deepEqual([U.cur,U.w[id],U.ch[1][1],U.turn],[0,0,3,T.turn+1],'the enemy takes it and gains a rod');
  T=go(T,'place',29);T.ch[0][1]=0;A(G.legal(T,{t:'wall',e:id,d:1}),'reinforcing needs no rod');A(G.legal(T,{t:'wall',e:id,d:-1}));const R=go(T,'wall',id);A.deepEqual([R.cur,R.w[id],R.r[id],R.ch[0][1],R.turn],[1,3,1,0,T.turn+1]);
  A(!G.legal(R,{t:'wall',e:id,d:-1}),'a reinforced rod stays');A(!G.legal(R,{t:'wall',e:id,d:1}));}
// the Energizer breaks a plain rod and its particle flies on; a reinforced rod stops that particle, and goes
for(const hard of[0,1]){const F=G.fresh(2);F.moved=[3,3];F.ch=[[1,0,0,0],[1,0,0,0]];put(F,12,0,2);put(F,29,1,1);const e=B.eid['12_13'];F.w[e]=hard?3:1;F.r[e]=hard;const T=go(F,'laser',12);A.equal(T.w[e],0);A.equal(T.r[e],0);A.equal(T.c[13].n,hard?0:1);}
// a rod on any side of a cell holds its atom: no countdown until the rod is gone
{const F=G.fresh(2);F.moved=[3,3];put(F,12,0,3);F.c[12].t=1;put(F,29,1,1);F.cur=1;const e=B.eid['12_13'];F.w[e]=1;let T=go(F,'place',29);A(!G.play(F,{t:'place',i:29}).fr.some(f=>f.decay===0));A.equal(T.c[12].t,1);F.w[e]=0;A(G.play(F,{t:'place',i:29}).fr.some(f=>f.decay===0));}
// the board can carry its own number of turns; expert starts plasma sooner, less so when big
A.equal(Engine(makeBoard('sq',null,{turns:5})).turns(),3);
for(const[size,n]of[[[5,6],2],[[6,8],2],[[8,10],3],[[9,12],4]])A.equal(Engine(makeBoard('sq',size)).hold,n,'hold '+size);
RULES.plasmaAbove=40;
// one line for every board and level
for(const[t,l]of[['sq',40],['tri',40],['pent',35],['mix',30],['hex',27]])for(const hard of[false,true])A.equal(Engine(makeBoard(t,null,{plasma:true,hard})).above(),l,'line '+t);
// the cell's shape sets the clock and the stocks: each side more, one turn fewer; one more rod per two extra sides; lasers are 2 everywhere
for(const[t,n,k]of[['tri',1,2],['mix',2,2],['sq',2,2],['pent',3,2],['hex',4,3]])/* k: rods */{const g=Engine(makeBoard(t,null,{turns:4,laser:true,rod:true}));A.equal(g.turns(),n,t);A.deepEqual(g.fresh(2).ch[0].slice(0,2),[2,k],t);}
// switched off: no plasma from anything, nothing to earn
{const O=makeBoard('sq',null,{plasma:false,laser:false,rod:false,ext:false}),g=Engine(O);for(let n=0;n<6;n++){let S=g.fresh(2),k=0;while(S.win<0&&k++<600){S=g.play(S,g.bot(S)).S;A(S.c.every(c=>!c.m));A.deepEqual(S.ch,[[0,0,0,0],[0,0,0,0]]);}A(S.win>=0);}
 const P=Engine(makeBoard('sq',null,{plasma:false})),F=P.fresh(2);F.moved=[3,3];F.ch=[[1,1,0,1],[1,0,0,0]];F.heat=90;put(F,12,0,1);put(F,29,1,1);A(P.legal(F,{t:'wall',e:B.eid['12_13'],d:1}),'no lock without plasma');A.equal(P.play(F,{t:'laser',i:12,d:1}).S.c[12].m,0);}
// the custom level moves the line
A.deepEqual(['stable','active','volatile','critical'].map(level=>Engine(makeBoard('sq',null,{level})).above()),[60,40,25,10]);
// lasers open after each player's first 3 turns
{RULES.laserFrom=3;const g=Engine(makeBoard('sq',null,{laser:true}));let S=g.fresh(2);const can=S=>S.c.some((c,i)=>g.legal(S,{t:'laser',i,d:1}));
  for(const i of[0,29,1,28,2,27]){A(!can(S),'locked on turn '+S.turn);S=g.play(S,{t:'place',i}).S;}A(can(S),'open on the fourth');A.deepEqual(S.lw,[0,0]);RULES.laserFrom=0;}
console.log('engine ok');
// A rod action that takes the turn waits for your first particle, so nobody is knocked out before placing one
{const b=makeBoard('sq'),g=Engine(b),e=b.eid['0_1'];let S=g.fresh(3);S=g.play(S,{t:'place',i:0}).S;S=g.play(S,{t:'wall',e,d:1}).S;S=g.play(S,{t:'place',i:29}).S;
  A.equal(S.cur,2);A(!g.legal(S,{t:'wall',e,d:1}));A(!g.legal(S,{t:'wall',e,d:-1}));A(g.legal(S,{t:'place',i:14}));}
console.log('first-turn rods ok');
// the countdown badge stays inside its own cell on every shape and size
{const badgeSpot=new Function(src+';return badgeSpot')();for(const ty in SIZES){const Z=SIZES[ty];for(let c=Z.c[0];c<=Z.c[1];c+=Z.c[2])for(let r=Z.r[0];r<=Z.r[1];r+=Z.r[2]){const b=makeBoard(ty,[c,r]);b.poly.forEach((P,i)=>{const q=badgeSpot(b,i);P.forEach(([x,y],k)=>{const[u,v]=P[(k+1)%P.length];A(((u-x)*(q.y-y)-(v-y)*(q.x-x))/Math.hypot(u-x,v-y)>=q.r,ty+' '+c+'x'+r+' cell '+i);});});}}
  // on an alloy shrunk until its smallest cell is 16 px, the badge grows to 8 px writing and still stays inside
  for(const m in ALLOYS)for(const z of [ALLOYS[m].z[0],ALLOYS[m].z.at(-1)]){const b=makeBoard('mix',[z[6],+m]),least=8.3/1.55*60*Math.min(...b.room)/16;b.poly.forEach((P,i)=>{const q=badgeSpot(b,i,least);A(q.r>=least-.01,'alloy '+m+' badge big enough');P.forEach(([x,y],k)=>{const[u,v]=P[(k+1)%P.length];A(((u-x)*(q.y-y)-(v-y)*(q.x-x))/Math.hypot(u-x,v-y)>=q.r,'alloy '+m+' '+z[6]+' cell '+i);});});}
  console.log('badges ok');}

// placing is free; reinforcing always takes the turn, even the rod just placed
{const g=Engine(makeBoard('sq',null,{rod:true}));let F=g.fresh(2);F.moved=[3,3];F.ch=[[0,1,0,0],[0,3,0,0]];put(F,12,0,1);put(F,29,1,1);const e=makeBoard('sq').eid['12_13'],m={t:'wall',e,d:1};
  let T=g.play(F,m).S;A(g.legal(T,m),'the rod just placed can be reinforced with none left');T=g.play(T,m).S;A.deepEqual([T.r[e],T.ch[0][1],T.cur],[1,0,1]);
  const N=g.fresh(2);N.ch=[[0,2,0,0],[0,2,0,0]];A(!g.legal(g.play(N,m).S,m),'not before your first particle');}
// instant decay: a triangle tip splits on its first particle and passes it on; no rod can wall it off, plasma swallows it
{const b=makeBoard('tri',[5,0],{tips:true}),g=Engine(b),tips=b.nb.map((l,i)=>l.length===1?i:-1).filter(i=>i>=0);A.equal(b.N,25);A.equal(tips.length,3);const t=tips[0],n=b.nb[t][0],F=g.fresh(2);F.moved=[3,3];put(F,tips[1],1,1);A.equal(g.need(F,t),1);
  let T=g.play(F,{t:'place',i:t}).S;A.deepEqual([T.c[t].n,T.c[n].n,T.c[n].o],[0,1,0]);
  F.c[n].m=3;T=g.play(F,{t:'place',i:t}).S;A.equal(T.c.reduce((a,c)=>a+(c.o===0?c.n:0),0),0,'plasma takes it');
  A(!Engine(makeBoard('tri',[5,0],{rod:true})).legal({...g.fresh(2),ch:[[0,2,0,0],[0,2,0,0]],moved:[3,3]},{t:'wall',e:b.eid[t+'_'+n],d:1}),'a tip cannot be walled off');}
// the 16-cell triangle is gone: a saved one opens on 25
A.deepEqual(fit('tri',[4,0]),[5,0]);
console.log('tips ok');
// a small board starts plasma at 50 (Meltdown 60); triangle plasma is gone by the third turn
A.equal(Engine(makeBoard('sq')).above(),40);A.equal(Engine(makeBoard('tri')).life(),RULES.triPlasma);A.equal(Engine(makeBoard('sq')).life(),RULES.plasmaTurns);
console.log('plasma ok');

// CROWD: random safe starts, tried 2000 times with the same dice. One alloy size in four here; ALL=1 checks every one (20 s)
{const{CROWD,seatsOn}=new Function(src+';return{CROWD,seatsOn}')(),most=(t,z)=>{const b=makeBoard(t,z),near=b.poly.map(p=>b.poly.map((q,j)=>j).filter(j=>p.some(a=>b.poly[j].some(c=>Math.hypot(a[0]-c[0],a[1]-c[1])<1))));
  let seed=1;const got=[];for(let n=0;n<2000;n++){let free=near.map((l,i)=>i),k=0;while(free.length){seed=seed*48271%2147483647;const v=free[seed%free.length];free=free.filter(j=>!near[v].includes(j));k++;}got.push(k);}
  let k=10;while(k>1&&got.filter(n=>n>=k).length<1800)k--;return k;};
  for(const t in SIZES){const{c:[a,b,s],r:[d,e,f]}=SIZES[t];for(let c=a;c<=b;c+=s)for(let r=d;r<=e;r+=f)if(''+fit(t,[c,r])===''+[c,r])A.equal(seatsOn(t,[c,r]),most(t,[c,r]),'CROWD '+t+' '+[c,r]);}
  let n=0;for(const m in ALLOYS){A.equal(CROWD[m].length,ALLOYS[m].z.length,'CROWD '+m);for(const q of ALLOYS[m].z)if(process.env.ALL||n++%4===0)A.equal(seatsOn('mix',[q[6],+m]),most('mix',[q[6],+m]),'CROWD alloy '+m+' '+q[6]);}
  console.log('crowd table ok');}
