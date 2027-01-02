// The tours: a short welcome on the first visit, and one the first time each thing is found (Critical, Meltdown, online).
// Captions that are also spoken, clips played by the real engine, and a look round the console.
// The page hands in what it needs; everything the tour changes is put back when it ends.
const Tour=({root,rules:R,std,tiers,makeBoard,Engine,colours,cfg,manual,calm,setTier,ui,keepCfg,toConsole,toMenu,slideTo,click,clunk,beep})=>{
const $=id=>document.getElementById(id),hole=root.querySelector('.hole'),hand=root.querySelector('.hand'),card=root.querySelector('.card'),demo=$('tdemo'),cam=document.createElement('div');cam.className='cam';demo.append(cam);
hand.innerHTML='<svg viewBox="0 0 48 60" aria-hidden="true"><path d="M17 4c3 0 5 2 5 5v17l3-1c2-1 4 0 5 2 3-1 5 0 6 2 4-1 7 1 7 5v9c0 10-6 15-15 15-7 0-10-3-13-8L6 38c-2-3 1-7 5-5l2 2V9c0-3 1-5 4-5z" fill="#f3ede4" stroke="#1a1611" stroke-width="3" stroke-linejoin="round"/></svg>';

// ---- clips: a position, some moves, and the frames the engine makes of them ----
const sim=(type,size,tier,setup,moves,show={})=>{const mine={...R};Object.assign(R,std);try{
  const hard=tier==='expert',B=makeBoard(type,size,{...tiers[tier],laser:hard,rod:hard,tier,hard,drill:type!=='mix'}),G=Engine(B);let S=G.fresh(2);
  S.moved=[1,1];S.turn=4;S.lw=[0,0];S.ch=[[2,2,2,0],[2,2,2,0]];
  const made=setup?setup(B,G):{};for(const[i,o,n]of made.atoms||[])Object.assign(S.c[i],{o,n});for(const i of made.plasma||[])S.c[i].m=G.life()-1;
  G.wake(S);G.press(S);
  const frames=[],shot=(s,more)=>frames.push({B,G,c:s.c.map(c=>({...c})),w:[...s.w],heat:s.heat,mark:G.above(),show,ms:600,...more});
  // a split gets a wind-up in slow motion (the first of a chain), its particles in flight, then the shockwave where it landed
  let wound=false;const act=f=>{const was=frames[frames.length-1];
    if(f.fl&&f.fl.length&&f.mid){if(!wound){wound=true;shot(was,{c:was.c.map((c,i)=>f.hot.includes(i)?{...c,n:G.need(was,i)}:{...c}),charge:f.hot,ms:700});}shot(f.mid,{fly:f.fl,hot:f.hot,ms:360});}
    const molten=f.post.c.map((c,i)=>c.m&&!was.c[i].m?i:-1).filter(i=>i>=0);shot(f.post,{beam:f.fx==='laser'?f.at:undefined,ice:f.fx==='ext'?f.at:undefined,hot:f.hot,molten,ms:f.fx==='laser'?750:420});};
  shot(S,{ms:1100});
  for(const[p,m]of moves(B,made)){S.cur=p;shot(S,{tap:m.i,wall:m.e,ms:550});const r=G.play(S,m);if(!r)continue;
    wound=false;for(const f of r.fr)if(f.post)act(f);S=r.S;}
  frames[frames.length-1].ms=1900;return frames;}finally{Object.assign(R,mine);}};
const put=(p,i)=>[p,{t:'place',i}],sides=(B,n,from=0)=>B.nb.findIndex((x,i)=>i>=from&&x.length===n);
const draw=f=>{const{B,G,c,w,show}=f,xs=B.poly.flat(),unit=Math.sqrt(B.W*B.H/B.N),r=unit*.13,pad=unit*.12,meter=show.meter?unit*.7:0;
  let s=`<svg class="demo" viewBox="${-pad} ${-pad} ${B.W+pad*2+meter} ${B.H+pad*2}" aria-hidden="true">`;
  c.forEach((q,i)=>{const p=B.pos[i];s+=`<polygon points="${B.poly[i].join(' ')}" fill="${q.m?'#3a1c6b':'#17130f'}" stroke="${q.m?'#9e64fa':q.x?'#9fdcff':'#6a5f52'}" stroke-width="${unit*(q.x?.08:.025)}"/>`;
    if(q.m)s+=`<path transform="translate(${p.x} ${p.y}) scale(${unit/90})" d="m4-24-20 26h13l-8 22 27-32h-15z" fill="#ece6ff"/>`;
    if(show.holds)s+=`<text x="${p.x}" y="${p.y}" font-size="${unit*.34}" fill="#b9aea2" text-anchor="middle" dominant-baseline="central">${G.need({c},i)-1}</text>`;
    const n=q.n,ripe=n&&G.need({c},i)-1<=n;
    for(let k=0;k<n;k++){const a=k*2*Math.PI/n-Math.PI/2,d=n>1?r*1.15:0;s+=`<circle class="${f.charge?.includes(i)?'charge':ripe?'ripe':''}" cx="${p.x+Math.cos(a)*d}" cy="${p.y+Math.sin(a)*d}" r="${r}" fill="${colours[q.o]}"/>`;}
    if(show.clock&&ripe&&q.t>0)s+=`<text x="${p.x+unit*.27}" y="${p.y+unit*.27}" font-size="${unit*.26}" font-weight="700" fill="${G.held({w},i)?'#8d857a':'#f3ede4'}" text-anchor="middle" dominant-baseline="central">${q.t}</text>`;
    if(f.tap===i)s+=`<circle class="tapped" cx="${p.x}" cy="${p.y}" r="${unit*.34}" fill="none" stroke="#f3ede4" stroke-width="${unit*.05}"/>`;});
  w.forEach((v,e)=>{if(!v&&f.wall!==e)return;const q=B.edges[e],dx=Math.cos(q.ang)*q.half*.8,dy=Math.sin(q.ang)*q.half*.8;s+=`<path d="M${q.x-dx} ${q.y-dy}L${q.x+dx} ${q.y+dy}" stroke="#d8cfc2" stroke-width="${unit*.13}" stroke-linecap="round" opacity="${v?1:.4}"/>`;});
  // effects: none of these in the calm version
  if(!calm){const ring=(i,col,wide,late=0)=>{const p=B.pos[i];s+=`<circle class="wave" cx="${p.x}" cy="${p.y}" r="${unit*.55}" fill="none" stroke="${col}" stroke-width="${unit*wide}" style="animation-delay:${late}ms"/>`;},from=B.pos[f.hot?.[0]??f.beam??f.molten?.[0]??0];
    // plasma races outward: each tile flashes a little after the one nearer the start
    for(const i of f.molten||[]){const late=Math.round(Math.hypot(B.pos[i].x-from.x,B.pos[i].y-from.y)/unit*70);s+=`<polygon class="flare" points="${B.poly[i].join(' ')}" fill="#e9dcff" style="animation-delay:${late}ms"/>`;ring(i,'#9e64fa',.09,late);}
    for(const i of f.charge||[]){const p=B.pos[i];s+=`<circle class="windup" cx="${p.x}" cy="${p.y}" r="${unit*.6}" fill="none" stroke="#ffd27a" stroke-width="${unit*.07}"/>`;}
    if(f.fly)for(const i of f.hot)ring(i,'#ffd27a',.12);
    for(const m of f.fly||[]){const a=B.pos[m.a],b=B.pos[m.b];s+=`<circle class="fly" cx="${a.x}" cy="${a.y}" r="${r*1.25}" fill="${colours[m.o]}" style="--x:${b.x-a.x}px;--y:${b.y-a.y}px;animation-duration:${Math.round(f.ms*pace)}ms"/>`;}
    if(f.ice!==undefined){ring(f.ice,'#9fdcff',.16);ring(f.ice,'#fff',.06,90);}}
  if(f.beam!==undefined){const p=B.pos[f.beam],d=`M${p.x} ${-pad}L${p.x} ${p.y}`;s+=`<path class="beam" d="${d}" stroke="#ff5a48" stroke-opacity=".45" stroke-width="${unit*.34}" stroke-linecap="round"/><path d="${d}" stroke="#ffd9d2" stroke-width="${unit*.1}" stroke-linecap="round"/>`;
    if(!calm)s+=`<rect class="flash" x="${-pad}" y="${-pad}" width="${B.W+pad*2+meter}" height="${B.H+pad*2}" fill="#ffb4a8"/><circle class="wave" cx="${p.x}" cy="${p.y}" r="${unit*.7}" fill="none" stroke="#ff8a7a" stroke-width="${unit*.14}"/>`;}
  if(meter){const x=B.W+pad*2,y=v=>B.H*(1-Math.min(100,v)/100);
    s+=`<rect x="${x}" y="0" width="${meter*.5}" height="${B.H}" rx="${meter*.2}" fill="#17130f" stroke="#e2a52c" stroke-width="${unit*.04}"/><rect x="${x+meter*.08}" y="${y(f.heat)}" width="${meter*.34}" height="${B.H-y(f.heat)}" fill="${f.heat>f.mark?'#9e64fa':'#4f8fd8'}"/><path d="M${x-meter*.1} ${y(f.mark)}h${meter*.7}" stroke="#ff5a48" stroke-width="${unit*.06}"/>`;}
  return s+'</svg>';};
const CLIPS={
  grid:()=>sim('sq',[3,3],'novice',null,()=>[put(0,4),put(1,2),put(0,4),put(0,6)]),
  limits:()=>sim('sq',[3,3],'novice',null,()=>[put(0,4),put(0,4),put(0,4),put(0,4)]),
  capture:()=>sim('sq',[3,3],'novice',()=>({atoms:[[4,0,3],[1,1,1],[5,1,1]]}),()=>[put(0,4)]),
  corner:()=>sim('sq',[3,3],'novice',null,()=>[put(0,0),put(0,0)]),
  wipe:()=>sim('sq',[3,3],'novice',null,()=>[put(0,1),put(1,0),put(0,1),put(1,0)]),
  meter:()=>sim('sq',[4,3],'mid',null,()=>[put(0,0),put(1,3),put(0,8),put(1,11)],{meter:true}),
  plasma:()=>sim('sq',[5,4],'mid',()=>({atoms:[[0,0,1],[1,1,2],[2,1,2],[3,1,2],[4,1,1],[8,1,3],[9,1,2],[13,1,3],[14,1,2],[19,1,1]]}),()=>[put(0,0)],{meter:true}),
  ext:()=>sim('sq',[4,3],'mid',()=>({atoms:[[1,0,2],[11,1,1]],plasma:[6]}),()=>[[0,{t:'ext',i:6}],put(0,4),put(1,7),[0,{t:'ext',i:1}]],{clock:true}),
  lasers:()=>sim('sq',[4,3],'expert',()=>({atoms:[[0,0,1],[5,1,1],[10,1,2]]}),()=>[[0,{t:'laser',i:5,d:1}],[0,{t:'laser',i:10,d:-1}]]),
  rod:()=>sim('sq',[4,3],'expert',()=>({atoms:[[0,0,1],[1,0,2],[11,1,1]]}),B=>{const e=B.eid['0_1'];return[[0,{t:'wall',e,d:1}],put(0,6),put(1,7),[0,{t:'wall',e,d:-1}]];},{clock:true})};
// A step has a budget of time; its clip runs quicker than a game does, so one loop fits it
let playing=0,frames=null,frame=0,pace=1;const stopClip=()=>{clearTimeout(playing);frames=null;cam.innerHTML='';cam.style.transform='';loud=true;},roll=()=>{if(!frames)return;const f=frames[frame];cam.innerHTML=draw(f);if(!calm)direct(f);if(frames.length<2)return;frame=(frame+1)%frames.length;if(!frame)loud=false;playing=setTimeout(roll,f.ms*pace);};
// The camera pushes in on a wind-up, shakes with a laser or a meltdown, and pulls back when it is over. Sounds once per clip.
let loud=true;const direct=f=>{const B=f.B,i=f.charge?.[0]??f.beam;
  if(i!==undefined){const p=B.pos[i];cam.style.transformOrigin=`${p.x/B.W*100}% ${p.y/B.H*100}%`;cam.style.transform='scale(1.22)';}else if(!f.fly&&!f.molten?.length)cam.style.transform='';
  if(f.beam!==undefined||f.molten?.length>1)demo.animate([{translate:'0 0'},{translate:'-6px 3px'},{translate:'5px -3px'},{translate:'-3px -2px'},{translate:'0 0'}],{duration:320});
  if(!loud)return;if(f.beam!==undefined)beep(1500,.35,'sawtooth',.05,90);else if(f.charge)beep(180,.5,'sine',.05,720);else if(f.fly)beep(190,.14,'square',.05,50);else if(f.ice!==undefined)beep(2100,.25,'triangle',.03,700);
  if(f.molten?.length){beep(760,.22,'sawtooth',.035,140);if(f.molten.length>1)beep(520,.4,'square',.025,380);}};
const total=f=>f.reduce((a,q)=>a+q.ms,0),quick=f=>Math.max(.3,Math.min(.7,budget()/total(f)));
const play=name=>{stopClip();if(!name)return 0;frames=CLIPS[name]();frame=0;pace=quick(frames);const long=total(frames)*pace;roll();return long;};

// ---- the scripts. say: the caption, which is also what is spoken ----
const land={at:'land'},desk={at:'console'},knob={at:'console',ring:'#knobbox'},close='#book .bkeys button:nth-child(2)';
const TOURS={
welcome:[
  {...land,wait:true,say:'Welcome to the reactor. Tap Start, sound on.'}, // browsers only let a page speak after a tap
  {...land,clip:'grid',say:'Place a particle, or add to your own.'},
  {...land,clip:'limits',say:'A square holds 3, a triangle 2. One more splits it.'},
  {...land,clip:'capture',say:'A split takes the neighbours. Last one wins.'},
  {...land,clip:'corner',say:'A square corner holds just 1.'},
  {...land,clip:'wipe',say:'Careless beside a corner? Out on turn two.'},
  {...knob,tier:'novice',say:'Stable mode is safe: no plasma, no powers.'},
  {...desk,ring:'.plate.modes',say:'Play bots, pass the phone, or go online.'},
  {...desk,ring:'#boards',say:'Pick a board. Alloy mixes shapes.'},
  {...land,ring:'#learn',say:'The Tutorial teaches the rest.'},
  {...land,ring:'#how',say:'How to play is the manual.'},
  {...land,book:'jump',card:'top',say:'Tap the index to jump.'},
  {...land,book:'open',ring:close,say:'Close it, and play.'}],
critical:[
  {...desk,tier:'mid',clip:'meter',say:'Activated atoms build pressure.'},
  {...desk,tier:'mid',clip:'plasma',say:'Past the mark, chains leave plasma.'},
  {...desk,tier:'mid',clip:'ext',say:'Earn extinguishers: clear plasma, or freeze an atom.'}],
meltdown:[
  {...desk,tier:'expert',clip:'lasers',say:'Two lasers: split or absorb. Both leave plasma.'},
  {...desk,tier:'expert',clip:'rod',say:'Control rods block particles and pause countdowns.'}],
online:[
  {...desk,net:true,ring:'.plate.modes',say:'Internet mode found. It is still pre-alpha.'},
  {...desk,net:true,slide:'right',ring:'#joinKey',say:'Press Start to host, or join with a code.'}]};

// ---- captions are always on screen; the voice is the device's own, and silent when Sound is off ----
const quiet=()=>window.speechSynthesis?.cancel(),speak=t=>{if(!window.speechSynthesis)return;quiet();if(!cfg.sound)return;const u=new SpeechSynthesisUtterance(t);u.lang='en-US';u.rate=1.25;speechSynthesis.speak(u);};
let STEPS=[],name='',at=0,own=null,onDesk=false,paused=false,timers=[],going=0,gen=0;
const later=(ms,f)=>{const my=gen;timers.push(setTimeout(()=>{if(my===gen)f();},calm?0:ms));};
// how long a step stays before the next one comes by itself: time to say it, and to see the clip through once
const budget=()=>name==='welcome'?3800:name==='critical'?4500:5500,length=(s,clip)=>Math.max(s.say.split(' ').length*(window.CR_TOUR_MS??310)+900,window.CR_TOUR_MS===0?0:Math.min(clip,budget()),name==='online'?5000:0);
// the whole of a tour, left alone, in seconds (the wait on Start not counted)
const seconds=n=>{const was=name;name=n;const all=TOURS[n].reduce((a,s)=>{if(s.wait)return a;const f=s.clip&&CLIPS[s.clip]();return a+length(s,f?total(f)*quick(f):0);},0);name=was;return all/1000;};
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
  if(cfg.tier!==tier)later(600,()=>{clunk();setTier(tier);if(!calm){beep(90,.3,'square',.08,40);$('knobbox').animate([{scale:1},{scale:1.09,offset:.35},{scale:.98,offset:.7},{scale:1}],{duration:380});}});
  if(s.at==='console')slideTo(s.slide||'mid');
  if(s.book){if($('book').hidden)manual.open();later(500,async()=>{await manual.lift();if(s.book==='jump')later(900,()=>manual.go(manual.pages.findIndex(q=>q&&q.head==='Lasers')));later(100,place);});}};
const show=k=>{at=k;gen++;timers.forEach(clearTimeout);timers=[];clearTimeout(going);paused=false;quiet();const s=STEPS[k],last=k===STEPS.length-1;
  $('tsay').textContent=s.say;$('tstep').textContent=(k+1)+' of '+STEPS.length;$('tnext').textContent=s.wait?'Start':last?'Done':'Next';$('tpause').hidden=!!s.wait;$('tskip').hidden=last;$('tback').disabled=!k;$('tpause').textContent='Pause';
  card.classList.toggle('tight',!!s.ring);root.hidden=false;demo.hidden=!s.clip;if(!calm)card.animate([{scale:.93,opacity:.2},{scale:1,opacity:1}],{duration:170,easing:'ease-out'});scene(s);const clip=play(s.clip);place();later(450,place);later(1100,place);$('tnext').focus({preventScroll:true});speak(s.say);if(!s.wait)advance(length(s,clip));};
const hold=()=>{paused=!paused;$('tpause').textContent=paused?'Resume':'Pause';if(paused){clearTimeout(going);clearTimeout(playing);quiet();}else{roll();speak(STEPS[at].say);advance(length(STEPS[at],0));}};
const seenKey=n=>'ad-tour-'+n,seen=n=>{try{return!!localStorage.getItem(seenKey(n));}catch(e){return true;}};
const start=n=>{if(!root.hidden)return;name=n;STEPS=TOURS[n];try{localStorage.setItem(seenKey(n),'1');}catch(e){}
  onDesk=!$('console').hidden;own={tier:cfg.tier,net:cfg.net,mode:cfg.mode,plasma:cfg.plasma,laser:cfg.laser,rod:cfg.rod,ext:cfg.ext,turns:cfg.turns};show(0);};
// Back to where it was called from: the console if something there was found, the main menu otherwise
const end=()=>{gen++;timers.forEach(clearTimeout);timers=[];clearTimeout(going);stopClip();quiet();root.hidden=true;if(!$('book').hidden)manual.close();$('netbox').classList.toggle('open',!!own?.net);
  if(own){Object.assign(cfg,own);own=null;keepCfg();ui();}if(onDesk&&name!=='welcome'){toConsole();slideTo('mid');}else toMenu();};
$('tnext').onclick=()=>{click();at<STEPS.length-1?show(at+1):end();};$('tpause').onclick=()=>{click();hold();};$('tback').onclick=()=>{click();if(at)show(at-1);};$('tskip').onclick=()=>{click();end();};
addEventListener('resize',place);document.addEventListener('visibilitychange',()=>{if(document.hidden&&!root.hidden&&!paused)hold();});
return{start,end,seen,seconds,tours:TOURS,clips:CLIPS};};
