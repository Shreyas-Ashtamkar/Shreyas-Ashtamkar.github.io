// The tours: a short welcome on the first visit, and one the first time each thing is found (Critical, Meltdown, online).
// Captions that are also spoken, clips played by the real engine, and a look round the console.
// The page hands in what it needs; everything the tour changes is put back when it ends.
const Tour=({root,rules:R,std,tiers,makeBoard,Engine,colours,cfg,manual,calm,setTier,ui,keepCfg,toConsole,toMenu,slideTo,click,clunk})=>{
const $=id=>document.getElementById(id),hole=root.querySelector('.hole'),hand=root.querySelector('.hand'),card=root.querySelector('.card'),demo=$('tdemo');
hand.innerHTML='<svg viewBox="0 0 48 60" aria-hidden="true"><path d="M17 4c3 0 5 2 5 5v17l3-1c2-1 4 0 5 2 3-1 5 0 6 2 4-1 7 1 7 5v9c0 10-6 15-15 15-7 0-10-3-13-8L6 38c-2-3 1-7 5-5l2 2V9c0-3 1-5 4-5z" fill="#f3ede4" stroke="#1a1611" stroke-width="3" stroke-linejoin="round"/></svg>';

// ---- clips: a position, some moves, and the frames the engine makes of them ----
const sim=(type,size,tier,setup,moves,show={})=>{const mine={...R};Object.assign(R,std);try{
  const hard=tier==='expert',B=makeBoard(type,size,{...tiers[tier],laser:hard,rod:hard,tier,hard,drill:type!=='mix'}),G=Engine(B);let S=G.fresh(2);
  S.moved=[1,1];S.turn=4;S.lw=[0,0];S.ch=[[2,2,2,0],[2,2,2,0]];
  const made=setup?setup(B,G):{};for(const[i,o,n]of made.atoms||[])Object.assign(S.c[i],{o,n});for(const i of made.plasma||[])S.c[i].m=G.life()-1;
  G.wake(S);G.press(S);
  const frames=[],shot=(s,more)=>frames.push({B,G,c:s.c.map(c=>({...c})),w:[...s.w],heat:s.heat,mark:G.above(),show,ms:600,...more});
  shot(S,{ms:1100});
  for(const[p,m]of moves(B,made)){S.cur=p;shot(S,{tap:m.i,wall:m.e,ms:550});const r=G.play(S,m);if(!r)continue;
    for(const f of r.fr)if(f.post)shot(f.post,{beam:f.fx==='laser'?f.at:undefined,ms:f.fx==='laser'?650:420});S=r.S;}
  frames[frames.length-1].ms=1900;return frames;}finally{Object.assign(R,mine);}};
const put=(p,i)=>[p,{t:'place',i}],sides=(B,n,from=0)=>B.nb.findIndex((x,i)=>i>=from&&x.length===n);
const draw=f=>{const{B,G,c,w,show}=f,xs=B.poly.flat(),unit=Math.sqrt(B.W*B.H/B.N),r=unit*.13,pad=unit*.12,meter=show.meter?unit*.7:0;
  let s=`<svg class="demo" viewBox="${-pad} ${-pad} ${B.W+pad*2+meter} ${B.H+pad*2}" aria-hidden="true">`;
  c.forEach((q,i)=>{const p=B.pos[i];s+=`<polygon points="${B.poly[i].join(' ')}" fill="${q.m?'#3a1c6b':'#17130f'}" stroke="${q.m?'#9e64fa':q.x?'#9fdcff':'#6a5f52'}" stroke-width="${unit*(q.x?.08:.025)}"/>`;
    if(q.m)s+=`<path transform="translate(${p.x} ${p.y}) scale(${unit/90})" d="m4-24-20 26h13l-8 22 27-32h-15z" fill="#ece6ff"/>`;
    if(show.holds)s+=`<text x="${p.x}" y="${p.y}" font-size="${unit*.34}" fill="#b9aea2" text-anchor="middle" dominant-baseline="central">${G.need({c},i)-1}</text>`;
    const n=q.n,ripe=n&&G.need({c},i)-1<=n;
    for(let k=0;k<n;k++){const a=k*2*Math.PI/n-Math.PI/2,d=n>1?r*1.15:0;s+=`<circle class="${ripe?'ripe':''}" cx="${p.x+Math.cos(a)*d}" cy="${p.y+Math.sin(a)*d}" r="${r}" fill="${colours[q.o]}"/>`;}
    if(show.clock&&ripe&&q.t>0)s+=`<text x="${p.x+unit*.27}" y="${p.y+unit*.27}" font-size="${unit*.26}" font-weight="700" fill="${G.held({w},i)?'#8d857a':'#f3ede4'}" text-anchor="middle" dominant-baseline="central">${q.t}</text>`;
    if(f.tap===i)s+=`<circle class="tapped" cx="${p.x}" cy="${p.y}" r="${unit*.34}" fill="none" stroke="#f3ede4" stroke-width="${unit*.05}"/>`;});
  w.forEach((v,e)=>{if(!v&&f.wall!==e)return;const q=B.edges[e],dx=Math.cos(q.ang)*q.half*.8,dy=Math.sin(q.ang)*q.half*.8;s+=`<path d="M${q.x-dx} ${q.y-dy}L${q.x+dx} ${q.y+dy}" stroke="#d8cfc2" stroke-width="${unit*.13}" stroke-linecap="round" opacity="${v?1:.4}"/>`;});
  if(f.beam!==undefined){const p=B.pos[f.beam];s+=`<path d="M${p.x} ${-pad}L${p.x} ${p.y}" stroke="#ff5a48" stroke-width="${unit*.12}" stroke-linecap="round"/>`;}
  if(meter){const x=B.W+pad*2,y=v=>B.H*(1-Math.min(100,v)/100);
    s+=`<rect x="${x}" y="0" width="${meter*.5}" height="${B.H}" rx="${meter*.2}" fill="#17130f" stroke="#e2a52c" stroke-width="${unit*.04}"/><rect x="${x+meter*.08}" y="${y(f.heat)}" width="${meter*.34}" height="${B.H-y(f.heat)}" fill="${f.heat>f.mark?'#9e64fa':'#4f8fd8'}"/><path d="M${x-meter*.1} ${y(f.mark)}h${meter*.7}" stroke="#ff5a48" stroke-width="${unit*.06}"/>`;}
  return s+'</svg>';};
const CLIPS={
  grid:()=>sim('sq',[3,3],'novice',null,()=>[put(0,4),put(1,2),put(0,4),put(0,6)]),
  limits:()=>sim('sq',[3,3],'novice',null,()=>[put(0,4),put(0,4),put(0,4),put(0,4)]),
  capture:()=>sim('sq',[3,3],'novice',()=>({atoms:[[4,0,3],[1,1,1],[5,1,1]]}),()=>[put(0,4)]),
  corner:()=>sim('sq',[3,3],'novice',null,()=>[put(0,0),put(0,0)]),
  alloy:()=>sim('mix',[21,'346'],'novice',null,()=>[],{holds:true}),
  wipe:()=>sim('tri',[4,0],'novice',B=>{const corner=sides(B,2);return{corner,beside:B.nb[corner].find(j=>B.nb[j].length===3)};},(B,{corner,beside})=>[put(0,beside),put(1,corner),put(0,beside),put(1,corner)]),
  stable:()=>sim('sq',[4,3],'novice',()=>({atoms:[[0,0,1],[1,0,2],[2,1,2],[5,1,3],[11,1,1]]}),()=>[put(0,0)]),
  timer:()=>sim('sq',[4,3],'novice',()=>({atoms:[[1,0,2],[11,1,1]]}),()=>[put(0,4),put(1,7),put(0,6),put(1,10),put(0,9),put(1,3)],{clock:true}),
  meter:()=>sim('sq',[4,3],'mid',null,()=>[put(0,0),put(1,3),put(0,8),put(1,11),put(0,1),put(0,1),put(1,2),put(1,2)],{meter:true}),
  plasma:()=>sim('sq',[5,4],'mid',()=>({atoms:[[0,0,1],[1,1,2],[2,1,2],[3,1,2],[4,1,1],[8,1,3],[9,1,2],[13,1,3],[14,1,2],[19,1,1]]}),()=>[put(0,0)],{meter:true}),
  ext:()=>sim('sq',[4,3],'mid',()=>({atoms:[[1,0,2],[11,1,1]],plasma:[6]}),()=>[[0,{t:'ext',i:6}],put(0,4),put(1,7),[0,{t:'ext',i:1}]],{clock:true}),
  lasers:()=>sim('sq',[4,3],'expert',()=>({atoms:[[0,0,1],[5,1,1],[10,1,2]]}),()=>[[0,{t:'laser',i:5,d:1}],[0,{t:'laser',i:10,d:-1}]]),
  danger:()=>sim('sq',[3,3],'expert',()=>({atoms:[[4,0,1],[0,1,1]],plasma:[1,3,5,7]}),()=>[[0,{t:'laser',i:4,d:1}]]),
  rod:()=>sim('sq',[4,3],'expert',()=>({atoms:[[0,0,1],[1,0,2],[11,1,1]]}),B=>{const e=B.eid['0_1'];return[[0,{t:'wall',e,d:1}],put(0,6),put(1,7),put(0,9),put(1,10),[0,{t:'wall',e,d:-1}]];},{clock:true})};
const PACE=.7; // clips run a little quicker than a game does
let playing=0,frames=null,frame=0;const stopClip=()=>{clearTimeout(playing);frames=null;demo.innerHTML='';},roll=()=>{if(!frames)return;const f=frames[frame];demo.innerHTML=draw(f);if(frames.length<2)return;frame=(frame+1)%frames.length;playing=setTimeout(roll,f.ms*PACE);};
const play=name=>{stopClip();if(!name)return 0;frames=CLIPS[name]();frame=0;const long=frames.length>1?frames.reduce((a,f)=>a+f.ms*PACE,0):0;roll();return long;};

// ---- the scripts. say: the caption, which is also what is spoken ----
const land={at:'land'},desk={at:'console'},knob={at:'console',ring:'#knobbox'},close='#book .bkeys button:nth-child(2)';
const TOURS={
welcome:[
  {...land,wait:true,say:'Welcome to the reactor. Tap Start, sound on.'}, // browsers only let a page speak after a tap
  {...land,clip:'grid',say:'Place a particle in an empty cell, or add to your own.'},
  {...land,clip:'limits',say:'A square holds 3, the 4th splits it. A triangle holds 2, a pentagon 4.'},
  {...land,clip:'capture',say:'A split takes the neighbours. Be the last one left.'},
  {...land,clip:'corner',say:'Corners hold less: a square corner, just 1.'},
  {...land,clip:'wipe',say:'Careless placing can wipe you out on turn two.'},
  {...land,clip:'alloy',say:'Alloy boards mix shapes. Use that.'},
  {...knob,tier:'novice',say:'Three modes. Stable is safe: no plasma, no superpowers.'},
  {...desk,ring:'#boards',say:'Pick a board shape.'},
  {...desk,ring:'.plate.modes',say:'Play bots or pass the phone. Configure the game, or go online.'},
  {...land,ring:'#learn',say:'The Tutorial teaches every mode.'},
  {...land,ring:'#how',say:'How to play is the full manual.'},
  {...land,book:'jump',card:'top',say:'Tap the index to jump anywhere.'},
  {...land,book:'open',ring:close,say:'Close it, and go play.'}],
critical:[
  {...desk,tier:'mid',clip:'meter',say:'Critical: safety is off. Every activated atom builds pressure, on the bar beside the board.'},
  {...desk,tier:'mid',clip:'plasma',say:'It is read when a chain ends. Past the mark, the next chain leaves plasma. Your tapped cell stays clear.'},
  {...desk,tier:'mid',clip:'timer',say:'An activated atom left alone splits by itself after a few turns.'},
  {...desk,tier:'mid',clip:'ext',say:'An extinguisher clears plasma or freezes a countdown for 3 turns. Earn one with 3 splits in a chain.'}],
meltdown:[
  {...knob,tier:'expert',say:'Meltdown gives you a kick: lasers and control rods. Plasma is on too.'},
  {...desk,tier:'expert',clip:'lasers',say:'The Energizer splits any atom. The De-energizer absorbs it. Both leave plasma.'},
  {...desk,tier:'expert',clip:'danger',say:'Careful: surrounded by plasma, your own split can cost you the game.'},
  {...desk,tier:'expert',say:'2 shots, 3 on hexagons, after your first 3 turns. A shot is your whole turn.'},
  {...desk,tier:'expert',clip:'rod',say:'A control rod pauses the countdown on both sides, and absorbs one particle.'}],
online:[
  {...desk,net:true,ring:'.plate.modes',say:'You’ve discovered internet mode. Bot and Human become online play, still pre-alpha.'},
  {...desk,net:true,slide:'right',ring:'#joinKey',say:'Press Start to host and share the code, or join a friend’s room with theirs.'}]};

// ---- captions are always on screen; the voice is the device's own, and silent when Sound is off ----
const quiet=()=>window.speechSynthesis?.cancel(),speak=t=>{if(!window.speechSynthesis)return;quiet();if(!cfg.sound)return;const u=new SpeechSynthesisUtterance(t);u.lang='en-US';u.rate=1.25;speechSynthesis.speak(u);};
let STEPS=[],name='',at=0,own=null,onDesk=false,paused=false,timers=[],going=0,gen=0;
const later=(ms,f)=>{const my=gen;timers.push(setTimeout(()=>{if(my===gen)f();},calm?0:ms));};
// how long a step stays before the next one comes by itself: time to say it, and to see the clip through once
const length=(s,clip)=>Math.max(s.say.split(' ').length*(window.CR_TOUR_MS??310)+900,window.CR_TOUR_MS===0?0:Math.min(clip,6500));
const advance=ms=>{clearTimeout(going);if(at<STEPS.length-1)going=setTimeout(()=>window.speechSynthesis?.speaking&&cfg.sound?advance(300):show(at+1),ms);};
const place=()=>{if(root.hidden)return;const s=STEPS[at],t=s.ring&&document.querySelector(s.ring);
  root.classList.toggle('plain',!t&&!s.slide&&!s.book);hole.hidden=hand.hidden=!t;const h=card.offsetHeight,top=10,bottom=innerHeight-h-10;
  if(!t){card.style.top=(s.card==='mid'?Math.min(bottom,160):s.card==='top'?top:s.clip&&s.at==='console'||s.slide?bottom:Math.max(top,(innerHeight-h)/2))+'px';return;}
  const r=t.getBoundingClientRect(),high=r.top+r.height/2>innerHeight/2;Object.assign(hole.style,{left:r.left-4+'px',top:r.top-4+'px',width:r.width+8+'px',height:r.height+8+'px'});
  // the card takes the far half, and the hand comes from the card's side
  card.style.top=(high?top:bottom)+'px';hand.classList.toggle('down',high);hand.style.left=Math.min(innerWidth-48,r.left+r.width/2-17)+'px';hand.style.top=(high?r.top-46:r.bottom-14)+'px';};
// Every step sets the whole scene, so any step can be jumped to
const scene=s=>{if(!s.book&&!$('book').hidden)manual.close();
  if(s.at==='console')toConsole();else if($('land').hidden)toMenu();
  const net=!!s.net;if(cfg.net!==net){if(!s.slide&&net)later(300,()=>{$('netbox').classList.add('open');cfg.net=true;cfg.mode='online';clunk();ui();later(450,place);});
    else{cfg.net=net;cfg.mode=net?'online':own.mode;}}
  if(!net)$('netbox').classList.remove('open');
  const tier=s.tier||own.tier;ui();
  if(cfg.tier!==tier)later(600,()=>{clunk();setTier(tier);});
  if(s.at==='console')slideTo(s.slide||'mid');
  if(s.book){if($('book').hidden)manual.open();later(500,async()=>{await manual.lift();if(s.book==='jump')later(900,()=>manual.go(manual.pages.findIndex(q=>q&&q.head==='Lasers')));later(100,place);});}};
const show=k=>{at=k;gen++;timers.forEach(clearTimeout);timers=[];clearTimeout(going);paused=false;quiet();const s=STEPS[k],last=k===STEPS.length-1;
  $('tsay').textContent=s.say;$('tstep').textContent=(k+1)+' of '+STEPS.length;$('tnext').textContent=s.wait?'Start':last?'Done':'Next';$('tpause').hidden=!!s.wait;$('tskip').hidden=last;$('tpause').textContent='Pause';
  card.classList.toggle('tight',!!s.ring);root.hidden=false;scene(s);const clip=play(s.clip);place();later(450,place);later(1100,place);$('tnext').focus({preventScroll:true});speak(s.say);if(!s.wait)advance(length(s,clip));};
const hold=()=>{paused=!paused;$('tpause').textContent=paused?'Resume':'Pause';if(paused){clearTimeout(going);clearTimeout(playing);quiet();}else{roll();speak(STEPS[at].say);advance(length(STEPS[at],0));}};
const seenKey=n=>'ad-tour-'+n,seen=n=>{try{return!!localStorage.getItem(seenKey(n));}catch(e){return true;}};
const start=n=>{if(!root.hidden)return;name=n;STEPS=TOURS[n];try{localStorage.setItem(seenKey(n),'1');}catch(e){}
  onDesk=!$('console').hidden;own={tier:cfg.tier,net:cfg.net,mode:cfg.mode,plasma:cfg.plasma,laser:cfg.laser,rod:cfg.rod,ext:cfg.ext,turns:cfg.turns};show(0);};
// Back to where it was called from: the console if something there was found, the main menu otherwise
const end=()=>{gen++;timers.forEach(clearTimeout);timers=[];clearTimeout(going);stopClip();quiet();root.hidden=true;if(!$('book').hidden)manual.close();$('netbox').classList.toggle('open',!!own?.net);
  if(own){Object.assign(cfg,own);own=null;keepCfg();ui();}if(onDesk&&name!=='welcome'){toConsole();slideTo('mid');}else toMenu();};
$('tnext').onclick=()=>{click();at<STEPS.length-1?show(at+1):end();};$('tpause').onclick=()=>{click();hold();};$('tskip').onclick=()=>{click();end();};
addEventListener('resize',place);document.addEventListener('visibilitychange',()=>{if(document.hidden&&!root.hidden&&!paused)hold();});
return{start,end,seen,tours:TOURS,clips:CLIPS};};
