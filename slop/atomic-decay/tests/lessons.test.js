// Run: node slop/atomic-decay/tests/lessons.test.js  — every lesson on the real engine: its answer wins, and how many first moves can.
const fs=require('fs'),path=require('path'),A=require('assert');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8'),src=id=>html.match(new RegExp('<script id="'+id+'">([\\s\\S]*?)</script>'))[1];
const {LESSONS,Lesson,RULES}=new Function(src('engine')+src('lessons')+';return{LESSONS,Lesson,RULES}')();
const moves=T=>{const o=[];for(let i=0;i<T.B.N;i++)o.push({t:'place',i},{t:'laser',i,d:1},{t:'laser',i,d:-1},{t:'ext',i});T.B.edges.forEach((q,e)=>o.push({t:'wall',e,d:1},{t:'wall',e,d:-1}));return o.filter(m=>T.G.legal(T.S,m));};
const replay=(k,line)=>{const T=Lesson(k);for(const m of line)T.move(m);return T;};
// Every winning line, grouped by its first move
const search=k=>{const wins={},seen=new Map();let nodes=0;
  const go=line=>{const T=replay(k,line);if(T.end)return T.end==='won'?1:0;const key=JSON.stringify([T.S,T.left,T.ev]);if(seen.has(key))return seen.get(key);if(++nodes>40000)throw new Error('too big');
    let n=0;for(const m of moves(T)){const v=go([...line,m]);if(v&&!line.length)wins[JSON.stringify(m)]=v;n+=v;}seen.set(key,n);return n;};
  try{go([]);}catch(e){return{wins,nodes,cut:true};}return{wins,nodes};};
A.equal(LESSONS.length,12);
const show=process.argv.includes('--search');
LESSONS.forEach((L,k)=>{const T=Lesson(k);for(const m of L.sol){const r=T.real(m);A(T.move(r),`${k+1} ${L.n}: ${JSON.stringify(m)} is not legal`);}
  if(show){const s=search(k);console.log(k+1,L.n,T.end,'first moves that can win:',Object.keys(s.wins).length,JSON.stringify(s.wins).slice(0,200),s.cut?'(search cut)':'');}
  else A.equal(T.end,'won',`${k+1} ${L.n}: the answer ends ${T.end||'open'}`);});
console.log('lessons ok');
