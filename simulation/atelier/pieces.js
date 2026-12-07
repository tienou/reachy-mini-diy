"use strict";
(() => {
  const panel = document.querySelector("#pieces");
  const canvas = panel.querySelector("canvas");
  const select = panel.querySelector("select");
  const slider = panel.querySelector("input");
  const isolate = panel.querySelector("#isoler-piece");
  const status = panel.querySelector("#info-pieces");
  const openButton = document.querySelector("#ouvrir-pieces");
  const instances = [];
  let gl, program, locations, loading, drag, selected, isolated = false;
  let yaw = -.82, tilt = .34, zoom = 1;

  // Déplacements en mm depuis la pose montée. Les paires suivent leur propre côté.
  const offsets = {
    body_foot:[0,0,-85], body_turning:[0,-48,-44], body_down:[-30,-147,-5],
    body_top:[-25,197,38], platine_henge:[0,-28,12], contreplaque:[0,25,48],
    head_back:[-95,45,75], head_front:[98,-8,83], head_mic:[0,0,145],
    monture:[165,-8,83], lens_cap:[200,35,95], antenna_holder:[-25,58,98],
    antenna_interface:[-34,80,113], pastille:[-36,103,114], cou_avec:[-28,-5,50],
    chapeau:[-45,-48,66], cassette:[0,35,114], couvercle:[-48,91,36],
    "patte-hp":[24,43,47], "platine-amovible":[-40,60,-52],
    cartouche:[-75,22,-74], "bride-cartouche":[-72,30,-55], "insert-jack":[-80,-42,-60]
  };
  const bilateral = /^(antenna_|pastille|lens_cap|platine-amovible|patte-hp)/;
  const colors = [[.22,.55,.63],[.28,.47,.74],[.85,.56,.27],[.42,.65,.49],[.65,.50,.70],[.51,.60,.67]];
  const title = name => name.replace(/\.stl$/i,"").replace(/[_-]/g," ");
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
      const label=title(item.nom)+(poses.length>1?" · "+(poses.indexOf(pose)+1):"");
      instances.push({buffer,count:count*3,bounds,base,delta,item,label,size:rawHi.map((v,k)=>v-rawLo[k]),color:item.nom.startsWith("monture")?[.26,.34,.43]:colors[index%colors.length]});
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
      gl.uniform3fv(locations.couleur,pick?[(instances.indexOf(part)+1)/255,0,0]:part===selected?[.99,.64,.19]:part.color);
      gl.drawArrays(gl.TRIANGLES,0,part.count);
    }
    if(pick){
      const rect=canvas.getBoundingClientRect(), pixel=new Uint8Array(4);
      gl.readPixels(Math.floor((pick.x-rect.left)*W/w),H-1-Math.floor((pick.y-rect.top)*H/h),1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
      choose(instances[pixel[0]-1]);
    }
  }
  function choose(part) {
    selected=part;
    select.value=part?String(instances.indexOf(part)):"";
    isolate.disabled=!part;
    if(!part) isolated=false;
    isolate.setAttribute("aria-pressed",String(isolated));
    status.textContent=part?part.item.nom+" · "+part.size.map(n=>n.toLocaleString(activeLanguage,{maximumFractionDigits:1})).join(" × ")+" mm":"";
    draw();
  }
  async function load() {
    if(!gl) init();
    const response=await fetch("/pieces.json");if(!response.ok) throw Error("STL");
    const items=await response.json(); let side=0;
    for(const [i,item] of items.entries()){
      await loadItem(item,i,item.poses.length?0:side++);
      status.textContent=(i+1)+" / "+items.length+" STL";
    }
    const group=(key)=>{const g=document.createElement("optgroup");g.label=t(key);select.append(g);return g;};
    select.replaceChildren(new Option(t("Toutes les pièces"),""));
    const mounted=group("Pièces du robot"),extras=group("Gabarits et obturateurs");
    instances.forEach((p,i)=>(p.item.poses.length?mounted:extras).append(new Option(p.label,String(i))));
    choose(null);
  }
  const close=()=>{panel.hidden=true;openButton.setAttribute("aria-expanded","false");openButton.focus();};
  openButton.onclick=async()=>{
    panel.hidden=false;openButton.setAttribute("aria-expanded","true");panel.scrollIntoView({block:"nearest"});canvas.focus();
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
