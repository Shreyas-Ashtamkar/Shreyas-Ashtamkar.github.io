/* The moving parts of the console. Every switch is a strip of photos; a strip slid with CSS stops between two
   photos for a frame or two and shows half of each, which reads as flicker. So each switch is a small canvas that
   only ever draws one whole photo. `at` reads the switch's state from the page and says which photo fits it; the
   canvas walks there one photo at a time. Nothing here changes the game: index.html still owns every state. */
function Switches(calm){
  const on=(e,a='checked')=>e.getAttribute('aria-'+a)==='true',has=(e,c)=>e.classList.contains(c);
  const unit=e=>has(e,'open')?(has(e,'on')?3:2):has(e,'on')?5:0;
  const PARTS=[ // where, picture, photos in the strip, ms per photo, photo for the current state
    ['#net','net',4,55,e=>has(e.parentElement,'open')?(on(e)?3:2):0],
    ['.start','start',5,50,e=>has(e,'open')?(e.dataset.down?4:3):0],
    ['#knob','knob',13,24,()=>({novice:0,mid:6,expert:12})[document.getElementById('window').dataset.tier]??0],
    ['.bat','toggle',2,30,e=>on(e.parentElement)?1:0],
    ['.unit','cover',6,50,unit],
    ['#beam>i','laser',4,0,e=>e.parentElement.disabled?0:({plus:2,minus:3})[e.parentElement.dataset.mode]||1],
    ['#graph>i','rod',4,0,e=>e.parentElement.disabled?0:({plus:2,minus:3})[e.parentElement.dataset.mode]||1],
    ...['ext','fuse','link'].map(k=>[`#${k}>i`,k,2,0,e=>on(e.parentElement,'pressed')?1:0])];
  const strips={},sprites=new Map();let queued=0;
  // Unpacked once, up front: a photo that is first unpacked while it moves is what makes a phone stutter
  for(const [,name,n] of PARTS)strips[name]??=(async()=>{const im=new Image();im.src=`img/${name}.webp`;await im.decode();
    const w=im.naturalWidth/n,h=im.naturalHeight;return{w,h,cuts:await Promise.all(Array.from({length:n},(_,i)=>self.createImageBitmap?createImageBitmap(im,i*w,0,w,h):{im,x:i*w}))};})().catch(()=>null);
  const paint=(s,i)=>{const{w,h,cuts}=s.strip,c=s.cv.getContext('2d'),p=cuts[i];s.now=i;c.clearRect(0,0,w,h);p.im?c.drawImage(p.im,p.x,0,w,h,0,0,w,h):c.drawImage(p,0,0);s.cv.dataset.at=i;};
  const walk=s=>{if(s.timer||!s.strip)return;const to=s.at(s.el);if(s.now===to)return;
    if(s.now==null||calm||!s.ms||!s.el.offsetParent)return paint(s,to);
    let next=s.now+Math.sign(to-s.now);if(s.name==='cover')next=route(s.now,to);
    paint(s,next);s.timer=setTimeout(()=>{s.timer=0;walk(s);},s.ms);};
  // The small covers: closed 0, half 1, open 2 | open 3, half 4, closed 5 with the switch on. Off and on meet only when open
  const route=(a,b)=>(a<3)===(b<3)?a+Math.sign(b-a):a<3?a+1:a-1;
  const scan=()=>{queued=0;for(const[el,s]of sprites)if(!el.isConnected)sprites.delete(el);
    for(const[sel,name,,ms,at]of PARTS)document.querySelectorAll(sel).forEach(el=>{let s=sprites.get(el);
      if(!s||!s.cv.isConnected){s={el,name,ms,at,now:null,timer:0,cv:document.createElement('canvas')};s.cv.className='spr';s.cv.setAttribute('aria-hidden','true');el.prepend(s.cv);sprites.set(el,s);
        strips[name].then(strip=>{if(!strip)return;s.strip=strip;s.cv.width=strip.w;s.cv.height=strip.h;walk(s);});}
      else walk(s);});};
  const later=()=>{queued||=requestAnimationFrame(scan);};
  new MutationObserver(later).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class','aria-checked','aria-pressed','disabled','data-mode','data-tier','data-down','hidden']});
  const press=e=>{const s=e.target.closest?.('.start.open');document.querySelectorAll('.start[data-down]').forEach(x=>delete x.dataset.down);if(s&&e.type==='pointerdown')s.dataset.down=1;};
  for(const t of['pointerdown','pointerup','pointercancel'])document.addEventListener(t,press);
  scan();
}
