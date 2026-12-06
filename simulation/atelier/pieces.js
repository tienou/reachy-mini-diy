"use strict";
(() => {
  const panel = document.querySelector("#pieces");
  const grid = panel.querySelector("#grille-pieces");
  const detail = panel.querySelector("#detail-piece");
  const status = panel.querySelector("#info-pieces");
  const canvas = detail.querySelector("canvas");
  const cache = new Map();
  let gl, program, buffer, current, generation = 0, drag;
  let yaw = -.65, pitch = .48, zoom = 1;

  function initialize() {
    gl = canvas.getContext("webgl", {antialias:true, preserveDrawingBuffer:true});
    if (!gl) throw Error("WebGL indisponible");
    program = gl.createProgram();
    function attach(type, source) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader,source); gl.compileShader(shader);
      if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program,shader);
    }
    attach(gl.VERTEX_SHADER, `attribute vec3 p,n; uniform vec2 angle,scale; varying float light;
      vec3 turn(vec3 v){float a=angle.x,b=angle.y;
        vec3 w=vec3(cos(a)*v.x-sin(a)*v.y,sin(a)*v.x+cos(a)*v.y,v.z);
        return vec3(w.x,cos(b)*w.z+sin(b)*w.y, cos(b)*w.y-sin(b)*w.z);}
      void main(){vec3 v=turn(p); gl_Position=vec4(scale*v.xy,v.z*.36,1.);
        light=.48+.52*abs(dot(normalize(turn(n)),normalize(vec3(-.4,.7,-.6))));}`);
    attach(gl.FRAGMENT_SHADER,`precision mediump float; varying float light; uniform vec3 tint;
      void main(){gl_FragColor=vec4(light*tint,1.);}`);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program); buffer=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    for(const [name,offset] of [["p",0],["n",12]]) {
      const loc=gl.getAttribLocation(program,name); gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc,3,gl.FLOAT,false,24,offset);
    }
    gl.enable(gl.DEPTH_TEST); gl.clearColor(.09,.15,.22,1);
  }
  async function mesh(i, item) {
    if (cache.has(i)) return cache.get(i);
    const response=await fetch("/piece/"+i+".stl");
    if (!response.ok) throw Error(item.nom);
    const bytes=new DataView(await response.arrayBuffer()), count=bytes.getUint32(80,true);
    if (!count || 84+50*count!==bytes.byteLength) throw Error(item.nom);
    const vertices=new Float32Array(count*18), lo=[Infinity,Infinity,Infinity], hi=lo.map(()=>-Infinity);
    for(let f=0; f<count; f++) {
      const a=84+50*f;
      for(let v=0;v<3;v++) for(let k=0;k<3;k++){
        const value=bytes.getFloat32(a+12+v*12+k*4,true), o=f*18+v*6+k;
        lo[k]=Math.min(lo[k],value); hi[k]=Math.max(hi[k],value); vertices[o]=value;
      }
      const o=f*18, ux=vertices[o+6]-vertices[o], uy=vertices[o+7]-vertices[o+1], uz=vertices[o+8]-vertices[o+2];
      const vx=vertices[o+12]-vertices[o],vy=vertices[o+13]-vertices[o+1],vz=vertices[o+14]-vertices[o+2];
      const n=[uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx], len=Math.hypot(...n)||1;
      for(let v=0;v<3;v++) for(let k=0;k<3;k++) vertices[o+v*6+3+k]=n[k]/len;
    }
    const size=hi.map((x,k)=>x-lo[k]), radius=Math.hypot(...size)/2;
    for(let v=0;v<count*3;v++) for(let k=0;k<3;k++)
      vertices[v*6+k]=(vertices[v*6+k]-(lo[k]+hi[k])/2)/radius;
    const result={vertices,size:size.map(x=>x*item.mm),item,i};
    cache.set(i,result); return result;
  }
  function draw(model,w,h) {
    canvas.width=w; canvas.height=h; gl.viewport(0,0,w,h);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.uniform2f(gl.getUniformLocation(program,"angle"),yaw,pitch);
    gl.uniform2f(gl.getUniformLocation(program,"scale"),zoom*Math.min(1,h/w),zoom*Math.min(1,w/h));
    const colors=[[.36,.85,.85],[.99,.70,.41],[.60,.73,1],[.85,.65,.95],[.61,.85,.64]];
    gl.uniform3fv(gl.getUniformLocation(program,"tint"),colors[model.i%colors.length]);
    gl.bufferData(gl.ARRAY_BUFFER,model.vertices,gl.STATIC_DRAW); gl.drawArrays(gl.TRIANGLES,0,model.vertices.length/6);
  }
  function redraw() {
    if(current) draw(current,Math.max(1,canvas.clientWidth),Math.max(1,canvas.clientHeight));
  }
  function select(model) {
    current=model; grid.hidden=true; detail.hidden=false;
    detail.querySelector("h3").textContent=model.item.nom;
    detail.querySelector("p").textContent=model.size.map(x=>x.toLocaleString(activeLanguage,{maximumFractionDigits:1})).join(" × ")+" mm · ×"+model.item.quantite;
    yaw=-.65; pitch=.48; zoom=1; redraw(); canvas.focus();
  }
  document.querySelector("#retour-pieces").onclick=()=>{current=null;detail.hidden=true;grid.hidden=false;};
  document.querySelector("#ouvrir-pieces").onclick=async()=>{
    panel.showModal(); const run=++generation; grid.hidden=false; detail.hidden=true; current=null;
    try {
      if(!gl) initialize();
      const response=await fetch("/pieces.json"); if(!response.ok) throw Error("STL");
      const items=await response.json(); grid.replaceChildren();
      for(const [i,item] of items.entries()) {
        const model=await mesh(i,item); if(run!==generation || !panel.open) return;
        const btn=document.createElement("button"), img=new Image(), label=document.createElement("span");
        // Use the same offline renderer for the thumbnail and the per-piece orbit.
        const orientation=[yaw,pitch,zoom]; yaw=-.65;pitch=.48;zoom=1;
        draw(model,180,120); img.src=canvas.toDataURL();img.alt=""; [yaw,pitch,zoom]=orientation;
        if(current) redraw();
        label.textContent=item.nom.replace(/\.stl$/,"").replace(/[_-]/g," ")+" · ×"+item.quantite;
        btn.append(img,label);btn.title=item.nom;btn.onclick=()=>select(model);grid.append(btn);
        status.textContent=(i+1)+" / "+items.length+" STL";
      }
    } catch(error) {status.textContent=String(error);}
  };
  panel.onclose=()=>{generation++;current=null;};
  canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{if(drag){yaw+=(e.clientX-drag[0])*.012;pitch+=(e.clientY-drag[1])*.012;drag=[e.clientX,e.clientY];redraw();}};
  canvas.onlostpointercapture=()=>{drag=null;};
  canvas.onwheel=e=>{e.preventDefault();zoom=Math.max(.4,Math.min(3,zoom*Math.exp(-e.deltaY*.002)));redraw();};
  canvas.onkeydown=e=>{
    const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]}[e.key];
    if(d){e.preventDefault();yaw+=d[0];pitch+=d[1];redraw();}
  };
  window.addEventListener("resize",redraw);
})();
