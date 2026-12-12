"use strict";
(() => {
  const panel = document.querySelector("#pieces");
  const canvas = panel.querySelector("canvas");
  const legends = panel.querySelector("#noms-pieces");
  const ink = legends.getContext("2d");
  const select = panel.querySelector("select");
  const slider = panel.querySelector("input");
  const isolate = panel.querySelector("#isoler-piece");
  const status = panel.querySelector("#info-pieces");
  const toggle = document.querySelector("#ouvrir-pieces");
  const instances = [];
  let gl, program, locations, loading, drag, selected, isolated = false;
  let varianteChargee;
  let yaw = -.82, tilt = .34, zoom = 1;

  // Déplacements en mm depuis la pose montée. Les paires suivent leur propre côté.
  const offsets = {
    "coque-haute":[-25,197,38], "jupe.stl":[65,-105,8], "bague-HP":[65,45,95],
    "pied-Q1":[0,0,-85], "corps-bas-Q2":[-30,-147,-5], "plateau-rotation":[0,-48,-44],
    "dos-tete":[-95,45,75], "facade-centrale":[98,-8,83], "toit-micros":[0,0,145],
    "Grand-oeil":[120,-95,12], "Petit-oeil":[120,95,12], "Pont-x2":[62,90,25],
    "Platine-camera":[140,0,55], "bras-":[0,80,40], "cale-":[0,105,30],
    "support-antenne-":[-25,58,98], "cou-":[-28,-5,50], "selle-K":[-55,-50,60],
    "bague-S3":[-40,83,32], "option-couvercle":[-48,91,36],
    "Support-oeil-C3":[120,95,12], "Pont-oeil-C3":[62,90,25],
    "Jupe-K-EXT":[65,-105,8], "bague-collage-45-K":[65,45,95],
    "Pied-14mm-Q1":[0,0,-85], body_foot:[0,0,-85], body_turning:[0,-48,-44], "Corps-bas-Q2":[-30,-147,-5], body_down:[-30,-147,-5],
    body_top:[-25,197,38], platine_henge:[0,-28,12], contreplaque:[0,25,48],
    head_back:[-95,45,75], head_front:[98,-8,83], head_mic:[0,0,145],
    monture:[165,-8,83], lens_cap:[200,35,95], antenna_holder:[-25,58,98],
    antenna_interface:[-34,80,113], pastille:[-36,103,114], cou_avec:[-28,-5,50],
    chapeau:[-45,-48,66], cassette:[0,35,114], couvercle:[-48,91,36],
    "patte-hp":[24,43,47], "platine-amovible":[-40,60,-52],
    cartouche:[-75,22,-74], "bride-cartouche":[-72,30,-55], "insert-jack":[-80,-42,-60]
  };
  const bilateral = /^(antenna_|pastille|lens_cap|platine-amovible|patte-hp|Pont-x2|support-antenne-|bras-|cale-)/;
  const libre = {nom:"Filament au choix", rgb:[.66,.68,.69]};
  const noir = {nom:"Noir", rgb:[.12,.12,.12]};
  function filament(part) {
    const teinte = etat?.palette?.[etat.couleurs?.[part.zone]];
    if (!teinte) return /^(monture|pied-Q1|Grand-oeil|Petit-oeil|Pont-x2|Platine-camera|Pied-14mm-Q1|Support-oeil-C3|Pont-oeil-C3)/.test(part.item.nom) ? noir : libre;
    const [nom, hex] = teinte;
    return {nom, rgb:[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255)};
  }
  const names = {
    "coque-haute":"Coque supérieure", "jupe.stl":"Jupe · passage du bornier EXT",
    "corps-bas-Q2":"Corps inférieur · support Pololu Q2", "pied-Q1":"Pied 14 mm · support Pololu Q1",
    "plateau-rotation":"Plateau tournant", "dos-tete":"Arrière de tête", "facade-centrale":"Avant de tête",
    "toit-micros":"Toit des micros", "bague-HP":"Bague de collage du haut-parleur",
    "Petit-oeil":"Support du petit écran", "Pont-x2":"Pont de fixation de l’écran",
    "Grand-oeil":"Support du grand écran", "Platine-camera":"Platine caméra",
    "option-couvercle":"Couvercle DHT22", "bras-K-x6":"Bras AliExpress K",
    "Support-oeil-C3":"Support du petit écran", "Pont-oeil-C3":"Pont de fixation de l’écran",
    "Jupe-K-EXT":"Jupe · passage du bornier EXT", "bague-collage-45-K":"Bague de collage du haut-parleur",
    "support-antenne-gauche":"Support ouvert gauche · JR15", "support-antenne-droit":"Support ouvert droit · JR17",
    antenna_holder_l:"Support d’antenne G", antenna_holder_r:"Support d’antenne D", antenna_interface:"Interface d’antenne",
    "Corps-bas-Q2":"Corps inférieur · support Pololu Q2", body_down:"Coque inférieure", "Pied-14mm-Q1":"Pied 14 mm · support Pololu Q1", body_foot:"Pied", body_top:"Coque supérieure", body_turning:"Plateau tournant",
    "bride-cartouche":"Bride USB-C", "cartouche-usbc":"Cartouche USB-C", cassette:"Cassette NFC",
    chapeau:"Chapeau de bride", contreplaque:"Contre-plaque Henge / Servo", cou_avec:"Cou et selle de faisceau",
    couvercle:"Couvercle DHT22", essai:"Gabarit de façade", head_back:"Arrière de tête", head_front:"Avant de tête",
    head_mic:"Toit des micros", "insert-jack":"Insert jack 3,5 mm", jauge:"Jauge Phonocar",
    lens_cap_d30:"Bague du petit œil", lens_cap_d40:"Bague du grand œil", monture:"Monture des lunettes",
    "obturateur-jack":"Obturateur jack", "obturateur-voyant":"Obturateur du voyant", pastille:"Pastille d’antenne",
    "patte-hp":"Patte de haut-parleur", "platine-amovible":"Platine de fusible", platine_henge:"Platine Henge / Servo"
  };
  function title(part) {
    if (part.zone === "MOYEU_G") return t("Moyeu gauche");
    if (part.zone === "MOYEU_D") return t("Moyeu droit");
    const file = part.item.nom;
    const key = Object.keys(names).find(prefix => file.startsWith(prefix));
    const suffix = /(?:patte-hp-|platine-amovible-fusible-)([\w]+)\.stl$/.exec(file);
    return (key ? t(names[key]) : file.replace(/\.stl$/i,"").replace(/[_-]/g," ")) +
      (suffix ? " " + suffix[1] : "") + part.copy;
  }
  function init() {
    gl=canvas.getContext("webgl",{antialias:true});
    if (!gl) throw Error(t("WebGL indisponible"));
    program=gl.createProgram();
    function shader(type, source) {
      const sh=gl.createShader(type);
      gl.shaderSource(sh,source); gl.compileShader(sh);
      if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(sh));
      gl.attachShader(program,sh);
    }
    shader(gl.VERTEX_SHADER,`attribute vec3 p,n; uniform mat3 view; uniform vec3 delta,centre,scale;
      varying float lumiere; void main(){vec3 v=view*(p+delta-centre);
      gl_Position=vec4(v*scale,1.); lumiere=.47+.53*max(0.,dot(normalize(view*n),normalize(vec3(-.4,.75,-.55))));}`);
    shader(gl.FRAGMENT_SHADER,`precision mediump float; varying float lumiere; uniform vec3 couleur;
      uniform bool choisir; void main(){gl_FragColor=vec4(couleur*(choisir?1.:lumiere),1.);}`);
    gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    locations=Object.fromEntries(["view","delta","centre","scale","couleur","choisir"].map(k=>[k,gl.getUniformLocation(program,k)]));
    for(const k of ["p","n"]) {locations[k]=gl.getAttribLocation(program,k);gl.enableVertexAttribArray(locations[k]);}
    gl.enable(gl.DEPTH_TEST);
  }
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  async function loadItem(item,index,sideIndex) {
    const response=await fetch("/piece/"+index+".stl");
    if(!response.ok) throw Error(item.nom);
    const bytes=new DataView(await response.arrayBuffer()), count=bytes.getUint32(80,true);
    if(!count || bytes.byteLength!==84+count*50) throw Error(item.nom);
    const poses=item.poses.length?item.poses:[{rotation:[[1,0,0],[0,1,0],[0,0,1]],position:[0,0,0]}];
    for(const pose of poses) {
      const data=new Float32Array(count*18);
      const lo=[Infinity,Infinity,Infinity], hi=lo.map(()=>-Infinity);
      const rawLo=lo.slice(), rawHi=hi.slice();
      for(let f=0;f<count;f++){
        const start=f*18;
        for(let v=0;v<3;v++) {
          const raw=[0,1,2].map(k=>bytes.getFloat32(84+50*f+12+12*v+4*k,true)*item.mm);
          for(let k=0;k<3;k++){
            const x=dot(pose.rotation[k],raw)+pose.position[k];
            data[start+6*v+k]=x; lo[k]=Math.min(lo[k],x); hi[k]=Math.max(hi[k],x);
            rawLo[k]=Math.min(rawLo[k],raw[k]);rawHi[k]=Math.max(rawHi[k],raw[k]);
          }
        }
        const u=[0,1,2].map(k=>data[start+6+k]-data[start+k]);
        const v=[0,1,2].map(k=>data[start+12+k]-data[start+k]);
        const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
        const len=Math.hypot(...n)||1;
        for(let i=0;i<3;i++) for(let k=0;k<3;k++) data[start+i*6+3+k]=n[k]/len;
      }
      const centre=lo.map((x,k)=>(x+hi[k])/2);
      const bounds=[];
      for(const x of [lo[0],hi[0]]) for(const y of [lo[1],hi[1]]) for(const z of [lo[2],hi[2]]) bounds.push([x,y,z]);
      const cle=Object.keys(offsets).find(k=>item.nom.startsWith(k));
      const delta=cle?offsets[cle].slice():[0,0,0];
      if(bilateral.test(item.nom)) delta[1]*=Math.sign(centre[1])||1;
      const base=item.poses.length?[0,0,0]:[30-centre[0],275-centre[1],130-sideIndex*42-centre[2]];
      const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
      const copy=poses.length>1?" · "+(poses.indexOf(pose)+1):"";
      instances.push({buffer,count:count*3,bounds,base,delta,item,copy,centre,zone:pose.zone,size:rawHi.map((v,k)=>v-rawLo[k])});
    }
  }
  function drawNames(parts, axes, mid, pixels, w, h, ratio) {
    if(legends.width!==canvas.width || legends.height!==canvas.height){legends.width=canvas.width;legends.height=canvas.height;}
    ink.setTransform(ratio,0,0,ratio,0,0);
    ink.clearRect(0,0,w,h);
    ink.font = "12px system-ui, sans-serif";
    ink.textBaseline = "middle";
    const anchors = parts.map(part=>{
      const world=part.centre.map((v,k)=>v+part.shift[k]);
      return {part, x:w/2+(dot(axes[0],world)-mid[0])*pixels, y:h/2-(dot(axes[1],world)-mid[1])*pixels};
    }).filter(p=>p.x>=0 && p.x<=w && p.y>=0 && p.y<=h).sort((a,b)=>a.x-b.x);
    const split=Math.ceil(anchors.length/2);
    for (const [side,column] of [anchors.slice(0,split),anchors.slice(split)].entries()) {
      column.sort((a,b)=>a.y-b.y);
      const maxRows=Math.max(1,Math.floor(h/20));
      // Sur les petits écrans, garder la sélection et répartir les autres noms.
      const shown=column.length<=maxRows?column:column.filter((p,i)=>
        p.part===selected || Math.floor((i+1)*Math.max(1,maxRows-1)/column.length)>Math.floor(i*Math.max(1,maxRows-1)/column.length));
      let last=0;
      shown.forEach(({part,x,y},i)=>{
        const cy=Math.min(h-10-20*(shown.length-i-1),Math.max(last+20,y,10));
        last=cy;
        const name=label(part), width=Math.min(w*.41,ink.measureText(name).width+12);
        const left=side?w-width-4:4, edge=side?left:left+width;
        ink.strokeStyle=part===selected?"#935306":"#445d68";
        ink.beginPath();ink.moveTo(x,y);ink.lineTo(edge,cy);ink.stroke();
        ink.fillStyle=ink.strokeStyle;ink.beginPath();ink.arc(x,y,2,0,Math.PI*2);ink.fill();
        ink.fillStyle=part===selected?"#ffdfa0":"#f8fbfced";ink.fillRect(left,cy-8,width,16);
        ink.fillStyle="#182d39";ink.fillText(name,left+6,cy,width-12);
      });
    }
  }
  function draw(pick) {
    if(panel.hidden || !gl || !instances.length) return;
    const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h) return;
    const ratio=Math.min(window.devicePixelRatio||1,2);
    const W=Math.round(w*ratio),H=Math.round(h*ratio);
    if(canvas.width!==W||canvas.height!==H){canvas.width=W;canvas.height=H;}
    gl.viewport(0,0,W,H);
    if(pick){gl.disable(gl.DITHER);gl.clearColor(0,0,0,1);}
    else {gl.enable(gl.DITHER);gl.clearColor(.929,.949,.957,1);}
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const a=Math.cos(yaw), b=Math.sin(yaw), c=Math.cos(tilt), d=Math.sin(tilt);
    const axes=[[-b,a,0],[-a*d,-b*d,c],[-a*c,-b*c,-d]];
    const matrix=[0,1,2].flatMap(k=>axes.map(axis=>axis[k]));
    gl.uniformMatrix3fv(locations.view,false,matrix);
    const visible=isolated&&selected?[selected]:instances;
    const lo=[Infinity,Infinity,Infinity],hi=lo.map(()=>-Infinity);
    for(const part of visible){
      part.shift=part.base.map((x,k)=>x+part.delta[k]*Number(slider.value)/100);
      for(const corner of part.bounds){
        const world=corner.map((x,k)=>x+part.shift[k]);
        for(let k=0;k<3;k++){const v=dot(axes[k],world);lo[k]=Math.min(lo[k],v);hi[k]=Math.max(hi[k],v);}
      }
    }
    const mid=lo.map((x,k)=>(x+hi[k])/2);
    const origin=[0,1,2].map(k=>mid.reduce((sum,v,j)=>sum+v*axes[j][k],0));
    const pixels=.94*Math.min(w/Math.max(1,hi[0]-lo[0]),h/Math.max(1,hi[1]-lo[1]))*zoom;
    gl.uniform3fv(locations.centre,origin);gl.uniform3f(locations.scale,2*pixels/w,2*pixels/h,1.95/Math.max(1,hi[2]-lo[2]));
    gl.uniform1i(locations.choisir,pick?1:0);
    for(const part of visible){
      gl.bindBuffer(gl.ARRAY_BUFFER,part.buffer);
      gl.vertexAttribPointer(locations.p,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(locations.n,3,gl.FLOAT,false,24,12);
      gl.uniform3fv(locations.delta,part.shift);
      gl.uniform3fv(locations.couleur,pick?[(instances.indexOf(part)+1)/255,0,0]:filament(part).rgb);
      gl.drawArrays(gl.TRIANGLES,0,part.count);
    }
    if(pick){
      const rect=canvas.getBoundingClientRect(), pixel=new Uint8Array(4);
      gl.readPixels(Math.floor((pick.x-rect.left)*W/w),H-1-Math.floor((pick.y-rect.top)*H/h),1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
      choose(instances[pixel[0]-1]);
    } else drawNames(visible, axes, mid, pixels, w, h, ratio);
  }
  function choose(part) {
    selected=part;
    select.value=part?String(instances.indexOf(part)):"";
    isolate.disabled=!part;
    if(!part) isolated=false;
    isolate.setAttribute("aria-pressed",String(isolated));
    status.textContent=part?t(filament(part).nom)+" · "+grammes(part.item.grammesPLA)+" · "+part.item.nom+" · "+part.size.map(n=>n.toLocaleString(activeLanguage,{maximumFractionDigits:1})).join(" × ")+" mm":"";
    draw();
  }
  async function load() {
    if(!gl) init();
    const response=await fetch("/pieces.json");if(!response.ok) throw Error("STL");
    const items=await response.json(); let side=0;
    for(const [i,item] of items.entries()){
      await loadItem(item,item.indexSTL ?? i,item.poses.length?0:side++);
      status.textContent=(i+1)+" / "+items.length+" STL";
    }
    fillOptions();
    choose(null);
  }
  function label(part) {
    const teinte = filament(part);
    return teinte === libre ? title(part) : title(part)+" · "+t(teinte.nom);
  }
  function grammes(poids) {
    return Number.isFinite(poids) ? poids.toLocaleString(activeLanguage,{maximumFractionDigits:2})+" g" : t("Poids à mesurer");
  }
  function poidsTotal(parts) {
    if(parts.some(p=>!Number.isFinite(p.item.grammesPLA))) return null;
    return parts.reduce((s,p)=>s+Math.round(p.item.grammesPLA*100),0)/100;
  }
  function fillOptions() {
    select.replaceChildren(new Option(t("Toutes les pièces"),""));
    const parCouleur=new Map();
    for (const part of instances) {
      const nom=filament(part).nom;
      if(!parCouleur.has(nom)) parCouleur.set(nom,[]);
      parCouleur.get(nom).push(part);
    }
    const bilan=panel.querySelector("#bilan-pla dl");
    bilan.replaceChildren();
    const noms=[...parCouleur.keys()].sort((a,b)=>
      Number(a===libre.nom)-Number(b===libre.nom) || t(a).localeCompare(t(b),activeLanguage));
    for(const nom of noms) {
      const parts=parCouleur.get(nom), poids=grammes(poidsTotal(parts));
      const groupe=document.createElement("optgroup");
      groupe.label=t(nom)+" · "+poids;
      for (const part of parts) groupe.append(new Option(title(part),String(instances.indexOf(part))));
      select.append(groupe);
      const couleur=document.createElement("dt"), masse=document.createElement("dd");
      couleur.textContent=t(nom); masse.textContent=poids;
      bilan.append(couleur,masse);
    }
    panel.querySelector("#total-pla").textContent=grammes(poidsTotal(instances));
  }
  function actualiserLegendes() {
    if(instances.length){fillOptions();choose(selected);}
  }
  document.addEventListener("atelier-langue",actualiserLegendes);
  document.addEventListener("atelier-filaments",actualiserLegendes);
  const close=()=>{panel.hidden=true;toggle.checked=false;toggle.setAttribute("aria-expanded","false");toggle.focus();};
  toggle.onchange=async()=>{
    if(!toggle.checked){close();return;}
    if(varianteChargee!==etat?.rotules){
      if(loading) await loading;
      for(const part of instances) gl.deleteBuffer(part.buffer);
      instances.length=0;selected=null;isolated=false;loading=null;
      varianteChargee=etat?.rotules;
    }
    panel.hidden=false;toggle.setAttribute("aria-expanded","true");panel.scrollIntoView({block:"nearest"});canvas.focus();
    if(!loading) loading=load().catch(error=>{
      for(const p of instances) gl.deleteBuffer(p.buffer); instances.length=0;loading=null;
      status.textContent=error.message;
    });
    await loading;draw();
  };
  panel.querySelector("#fermer-pieces").onclick=close;
  slider.oninput=()=>{slider.nextElementSibling.value=slider.value+" %";draw();};
  select.onchange=()=>choose(select.value===""?null:instances[Number(select.value)]);
  isolate.onclick=()=>{isolated=!isolated;zoom=1;choose(selected);};
  canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,yaw,tilt,moved:false};canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{if(!drag)return;const x=e.clientX-drag.x,y=e.clientY-drag.y;
    if(Math.hypot(x,y)>3) drag.moved=true;
    if(drag.moved){yaw=drag.yaw-x*.009;tilt=drag.tilt+y*.009;draw();}
  };
  canvas.onpointerup=e=>{if(drag&&!drag.moved)draw({x:e.clientX,y:e.clientY});drag=null;};
  canvas.onlostpointercapture=()=>{drag=null;};
  canvas.onwheel=e=>{e.preventDefault();zoom=Math.min(5,Math.max(.5,zoom*Math.exp(-e.deltaY*.002)));draw();};
  canvas.onkeydown=e=>{
    const deltas={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]};
    if(deltas[e.key]){e.preventDefault();const [a,b]=deltas[e.key];yaw+=a;tilt+=b;draw();}
  };
  panel.onkeydown=e=>{if(e.key==="Escape")close();};
  new ResizeObserver(()=>draw()).observe(canvas);
})();
