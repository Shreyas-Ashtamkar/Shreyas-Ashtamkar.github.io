// In-memory PeerJS stand-in: signalling + data channels over BroadcastChannel (same browser context).
(function(){
  const bc=n=>new BroadcastChannel(n);
  class Conn{
    constructor(peer,cid,role){
      this.peer=peer;this.cid=cid;this.role=role;this.h={};this.open=false;this.closed=false;this.ch=bc('conn:'+cid);
      this.ch.onmessage=e=>{const d=e.data;if(d.from===peer.id)return;
        if(d.k==='ready'&&role==='conn'){this._open();this.ch.postMessage({from:peer.id,k:'ack'});}
        else if(d.k==='ack'&&role==='host'){this._open();}
        else if(d.k==='data')this.emit('data',d.m);
        else if(d.k==='close')this._end();};
      if(role==='host')setTimeout(()=>this.ch.postMessage({from:peer.id,k:'ready'}),15);
    }
    _open(){if(!this.open&&!this.closed){this.open=true;this.emit('open');}}
    on(e,f){(this.h[e]=this.h[e]||[]).push(f);return this;}
    emit(e,a){(this.h[e]||[]).slice().forEach(f=>f(a));}
    send(m){if(!this.open||this.closed)return;const msg=JSON.parse(JSON.stringify(m));
      const W=window,post=()=>{if(!this.closed)this.ch.postMessage({from:this.peer.id,k:'data',m:msg});};
      if(m&&(m.t==='resync'||m.t==='state')){W.__cnt=W.__cnt||{};W.__cnt[m.t]=(W.__cnt[m.t]||0)+1;}
      const lat=W.__lat||0;if(!lat)return post();
      const t=Math.max(this._last||0,Date.now()+lat*(0.5+Math.random()));this._last=t;setTimeout(post,Math.max(0,t-Date.now()));}
    _end(){if(this.closed)return;this.closed=true;this.open=false;this.emit('close');setTimeout(()=>this.ch.close(),50);}
    close(){if(this.closed)return;this.ch.postMessage({from:this.peer.id,k:'close'});this._end();}
  }
  class Peer{
    constructor(id,opts){
      if(typeof id==='object'){opts=id;id=null;}
      window.__ice=opts;
      if(window.__sigFail){this.h={};this.destroyed=false;setTimeout(()=>this.emit('error',{type:'server-error'}),60);this.sig={close(){}};return;}
      this.id=id||'g'+Math.random().toString(36).slice(2,8);this.h={};this.destroyed=false;this.disconnected=false;
      this.sig=bc('peer:'+this.id);
      this.sig.onmessage=e=>{const d=e.data;
        if(d.k==='conn'){if(this.disconnected)return;const c=new Conn(this,d.cid,'host');bc('ack:'+d.cid).postMessage({ok:1});this.emit('connection',c);}};
      this.taken=false;
      if(id){const q=bc('who:'+id);q.onmessage=e=>{if(e.data==='here'){this.taken=true;}};q.postMessage('who');
        this.reg=bc('who:'+id);this.reg.onmessage=e=>{if(e.data==='who'&&!this.taken&&!this.destroyed)this.reg.postMessage('here');};}
      setTimeout(()=>{if(this.destroyed)return;if(this.taken)this.emit('error',{type:'unavailable-id'});else this.emit('open',this.id);},120);
    }
    on(e,f){(this.h[e]=this.h[e]||[]).push(f);return this;}
    emit(e,a){(this.h[e]||[]).slice().forEach(f=>f(a));}
    connect(rid){
      const cid=Math.random().toString(36).slice(2);const ack=bc('ack:'+cid);let got=false;
      ack.onmessage=()=>{got=true;ack.close();};
      const c=new Conn(this,cid,'conn');
      bc('peer:'+rid).postMessage({k:'conn',cid,from:this.id});
      setTimeout(()=>{if(!got&&!this.destroyed)this.emit('error',{type:'peer-unavailable'});},900);
      return c;
    }
    disconnect(){if(this.destroyed||this.disconnected)return;this.disconnected=true;setTimeout(()=>this.emit('disconnected',this.id),10);} // signalling lost; data channels stay up
    reconnect(){if(this.destroyed||!this.disconnected)return;if(window.__sigDown){setTimeout(()=>this.emit('disconnected',this.id),60);return;}this.disconnected=false;setTimeout(()=>this.emit('open',this.id),60);}
    destroy(){if(this.destroyed)return;this.destroyed=true;this.open=false;this.sig.close();try{this.reg&&this.reg.close();}catch(e){}setTimeout(()=>this.emit('close'),10);}
  }
  window.Peer=Peer;
})();
