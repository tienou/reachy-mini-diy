"use strict";
const fenetreCables = (() => {
  const image = document.querySelector("#robot");
  const calque = document.querySelector("#noms-cables");
  const ctx = calque.getContext("2d");
  const masque = document.createElement("canvas");
  const pick = masque.getContext("2d", {willReadFrequently:true});
  const retour = document.querySelector("#retour-cables");
  retour.onclick = () => commander("CABLE_TOUS");
  let reperes = {}, parPixel = [], zones = [], pointe = null, cadre;
  const couleur = c => "rgb("+c.couleur.map(v=>Math.round(v*255)).join(",")+")";
  const nom = c => c.nom ? t(c.nom) : t(c.de)+" → "+t(c.vers);

  function tracer() {
    const w=calque.clientWidth, h=calque.clientHeight;
    if(!w || !h || !image.naturalWidth) return;
    const ratio=Math.min(2,devicePixelRatio||1);
    if(calque.width!==Math.round(w*ratio)||calque.height!==Math.round(h*ratio)){
      calque.width=Math.round(w*ratio);calque.height=Math.round(h*ratio);
    }
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
    const facteur=Math.min(w/image.naturalWidth,h/image.naturalHeight);
    cadre={facteur,x:(w-image.naturalWidth*facteur)/2,y:(h-image.naturalHeight*facteur)/2};
    zones=[];
    const ids=Object.keys(reperes);
    document.querySelector("#fiche-cable").hidden=ids.length!==1;
    if(!ids.length || !etat?.catalogueCables) return;
    const seul=ids.length===1;
    if(seul){
      const titre=document.querySelector("#nom-cable-actif"),texte=nom(etat.catalogueCables[ids[0]]);
      if(titre.textContent!==texte) titre.textContent=texte;
    }
    const entries=[];
    function ajouter(id, point, texte) {
      if(!point) return;
      const x=cadre.x+point[0]*facteur,y=cadre.y+point[1]*facteur;
      if(!seul && (x<0 || y<0 || x>w || y>h)) return;
      entries.push({id,x,y,texte,teinte:couleur(etat.catalogueCables[id])});
    }
    for (const id of ids) {
      const c=etat.catalogueCables[id], pts=reperes[id].points;
      if(!c) continue;
      if(seul){
        ajouter(id,pts[0],t("Départ")+" · "+t(c.de));
        ajouter(id,pts[2],t("Arrivée")+" · "+t(c.vers));
      } else ajouter(id,pts[1],nom(c));
    }
    entries.sort((a,b)=>a.x-b.x);
    const split=Math.ceil(entries.length/2);
    const top=Math.min(104,h*.20), bottom=h-Math.min(82,h*.17);
    const pas=Math.max(16,Math.min(19,(bottom-top)/Math.max(1,split-1)));
    const capacity=Math.max(1,Math.floor((bottom-top)/pas+.001)+1);
    const labels=[];
    for(const [side,col] of [entries.slice(0,split),entries.slice(split)].entries()){
      col.sort((a,b)=>a.y-b.y);
      const shown=col.length<=capacity?col:col.filter((p,i)=>p.id===pointe ||
        Math.floor((i+1)*(capacity-1)/col.length)>Math.floor(i*(capacity-1)/col.length));
      let prev=top-pas;
      ctx.font="12px system-ui, sans-serif";
      for(const [i,p] of shown.entries()){
        const cy=Math.min(bottom-pas*(shown.length-i-1),Math.max(prev+pas,p.y,top));
        prev=cy;
        const width=Math.min(w*.43,ctx.measureText(p.texte).width+14);
        const left=side?w-width-5:5, edge=side?left:left+width;
        const focus=seul||p.id===pointe;
        ctx.strokeStyle=p.teinte;ctx.globalAlpha=focus?1:.6;
        ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(edge,cy);ctx.stroke();ctx.globalAlpha=1;
        ctx.fillStyle=p.teinte;ctx.beginPath();ctx.arc(p.x,p.y,focus?4:2,0,2*Math.PI);ctx.fill();
        labels.push({id:p.id,left,top:cy-8,width,cy,texte:p.texte,teinte:p.teinte,focus});
      }
    }
    ctx.textBaseline="middle";
    for(const p of labels){
      ctx.fillStyle=p.focus?"#0e2939":"#193243ed";ctx.fillRect(p.left,p.top,p.width,16);
      ctx.fillStyle=p.teinte;ctx.fillRect(p.left,p.top,3,16);
      ctx.fillStyle="#fff";ctx.fillText(p.texte,p.left+7,p.cy,p.width-12);
    }
    if(!seul) zones=labels;
  }

  function cible(e) {
    if(!cadre || parPixel.length===0) return null;
    const rect=image.getBoundingClientRect(), x=e.clientX-rect.left,y=e.clientY-rect.top;
    const label=zones.find(p=>x>=p.left&&x<=p.left+p.width&&y>=p.top&&y<=p.top+16);
    if(label) return label.id;
    const u=Math.floor((x-cadre.x)/cadre.facteur),v=Math.floor((y-cadre.y)/cadre.facteur);
    if(u<0||v<0||u>=masque.width||v>=masque.height) return null;
    const r=Math.ceil(4/cadre.facteur), left=Math.max(0,u-r), top=Math.max(0,v-r);
    const zone=pick.getImageData(left,top,Math.min(masque.width,u+r+1)-left,Math.min(masque.height,v+r+1)-top);
    let best=null, dist=r*r+1;
    for(let j=0;j<zone.height;j++) for(let i=0;i<zone.width;i++){
      const id=parPixel[zone.data[(j*zone.width+i)*4]],d=(left+i-u)**2+(top+j-v)**2;
      if(id && d<dist){best=id;dist=d;}
    }
    return best;
  }
  function survol(e) {
    const id=e?cible(e):null;
    if(pointe!==id){pointe=id;image.style.cursor=id?"pointer":"";tracer();}
  }
  async function afficher(buffer) {
    if(buffer.byteLength<8) return;
    const view=new DataView(buffer), n=view.getUint32(0), m=view.getUint32(4), offset=8+n;
    if(offset+m>=buffer.byteLength) return;
    const meta=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,8,n)));
    const carte=m?await createImageBitmap(new Blob([new Uint8Array(buffer,offset,m)],{type:"image/png"})):null;
    const jpeg=new Blob([new Uint8Array(buffer,offset+m)],{type:"image/jpeg"});
    const url=URL.createObjectURL(jpeg), ancien=image.src;
    try {
      image.src=url;await image.decode();image.hidden=false;
      reperes=meta;parPixel=[];
      if(carte){
        if(masque.width!==carte.width||masque.height!==carte.height){masque.width=carte.width;masque.height=carte.height;}
        pick.drawImage(carte,0,0);
        for(const [id,p] of Object.entries(meta)) parPixel[p.pixel]=id;
      }
      if(!pointe || !meta[pointe] || !carte){pointe=null;image.style.cursor="";}
      tracer();
    } finally {carte?.close();if(ancien.startsWith("blob:")) URL.revokeObjectURL(ancien);}
  }
  new ResizeObserver(tracer).observe(calque);
  return {afficher,cible,survol};
})();
