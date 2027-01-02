// Run: node slop/atomic-decay/tests/review.test.js [index.html]  — engine cases from the PR 29 reviews.
const fs=require('fs'),path=require('path'),A=require('assert/strict');
const src=fs.readFileSync(process.argv[2]||path.join(__dirname,'..','index.html'),'utf8').match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const {makeBoard,Engine,RULES}=new Function(src+';return{makeBoard,Engine,RULES}')();
let bad=0;const test=(name,f)=>{const keep={...RULES};try{for(const quick of[false,true])f(quick);console.log('OK  '+name);}catch(e){bad++;console.log('BAD '+name+' — '+e.message.split('\n')[0]);}Object.assign(RULES,keep);};
const table=(quick,type='sq',size=[5,6])=>{const B=makeBoard(type,size,{tier:'mid',turns:4}),G=Engine(B);
  const apply=(s,m)=>{if(m.t!=='quit')A.ok(G.legal(s,m),JSON.stringify(m));return G.play(s,m,quick).S;};
  return{B,G,apply,setup:(n,cells)=>cells.reduce((s,i)=>apply(s,{t:'place',i}),G.fresh(n))};};
test('B1 the bot takes an immediate win before any power',q=>{const{G,apply,setup}=table(q),s=setup(2,[11,12,13,12,11,12,13]);
  A.equal(apply(s,{t:'place',i:12}).win,1);for(let k=0;k<20;k++)A.equal(apply(s,G.bot(s)).win,1);});
test('N5 a departed player leaves nothing behind on their cell',q=>{const{G,apply,setup}=table(q);let s=setup(3,[12,0,20]);s.ch.forEach(h=>h[2]=2);
  for(const m of[{t:'ext',i:0},{t:'quit',p:1},{t:'place',i:0}])s=apply(s,m);A.equal(G.need(s,0),2);A.ok(!s.c[0].x);A.ok(G.active(s,0));});
test('N6 a departing player passes no short turn on',q=>{const{apply,setup}=table(q);RULES.perTurn=3;
  let s=apply(setup(3,[12,13,14,0]),{t:'quit',p:1});A.equal(s.cur,2);A.equal(s.left,0);A.ok(!s.used);
  for(const i of[20,21,22]){A.equal(s.cur,2);s=apply(s,{t:'place',i});}A.equal(s.cur,0);});
test('N6 someone else leaving keeps the mover\'s turn',q=>{const{apply,setup}=table(q);RULES.perTurn=3;let s=setup(3,[12,13]);s=apply(s,{t:'quit',p:2});A.equal(s.cur,0);A.equal(s.left,1);});
test('R1 no whole-turn rod action before a first particle, 3 and 4 players',q=>{for(const n of[3,4]){const{B,G,apply}=table(q),e=B.eid['0_1'];
  let s=apply(G.fresh(n),{t:'place',i:0});s=apply(s,{t:'wall',e,d:1});s=apply(s,{t:'place',i:29});
  for(let p=2;p<n;p++){A.equal(s.cur,p);A.ok(!G.legal(s,{t:'wall',e,d:1}));A.ok(!G.legal(s,{t:'wall',e,d:-1}));s=apply(s,{t:'place',i:14+p*3});}
  A.ok(G.legal(s,{t:'wall',e,d:1})&&G.legal(s,{t:'wall',e,d:-1}));}});
if(bad){console.log(bad+' review case(s) failed');process.exit(1);}// the What's new card says exactly what the release notes say
{const{readFileSync}=require('fs'),{join}=require('path'),dir=join(__dirname,'..'),md=readFileSync(join(dir,'RELEASES.md'),'utf8'),html=readFileSync(join(dir,'index.html'),'utf8');
  const NEWS=new Function(html.match(/<script id="news-data">([\s\S]*?)<\/script>/)[1]+';return NEWS;')(),assert=require('assert');
  for(const[v,l]of NEWS){const sec=md.split(/^## /m).find(s=>s.startsWith('v'+v+' '));assert.deepStrictEqual(l.map(q=>q[1]),sec.split('\n').filter(s=>s.startsWith('- ')).map(s=>s.slice(2)),'news '+v);}
  assert.ok(html.includes('>v'+NEWS[0][0]+'<'),'the newest news is the version on the menu');}
console.log('review ok');
