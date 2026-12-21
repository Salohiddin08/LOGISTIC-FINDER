/* Original procedural 3D road tractor and semitrailer.
   All coordinates are 3D; projected onto a local Canvas 2D with depth sorting,
   face culling and shaded materials. No CDN, no assets, no WebGL requirement.
   Draw only on interaction, resize, or a short transition. */
(function(root){
 'use strict';
 const TAU=Math.PI*2;
 const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{let l=Math.hypot(...a)||1;return a.map(v=>v/l)},avg=p=>[0,1,2].map(i=>p.reduce((v,x)=>v+x[i],0)/p.length);
 const rgb=(s)=>[parseInt(s.slice(1,3),16),parseInt(s.slice(3,5),16),parseInt(s.slice(5,7),16)];
 const colors={cab:'#a8c2d1',cabLight:'#d4e5ed',trim:'#506d81',dark:'#202c37',glass:'#162d43',wind:'#32546a',tire:'#20252d',rubber:'#303b44',rim:'#a8bbc9',hub:'#617c8f',frame:'#3a4955',metal:'#708d9f',panel:'#405b70',panelLight:'#7199ad',ice:'#8adbf1',amber:'#e2b57f',red:'#b94a4d',white:'#dff5ff',grille:'#18252f'};
 function geometry(){
  const faces=[];
  function face(p,mat,center,normal,shine=.25,edge=false){
   let n=normal||unit(cross(sub(p[1],p[0]),sub(p[2],p[0]))),c=avg(p);
   if(center&&dot(n,sub(c,center))<0)n=n.map(x=>-x);
   faces.push({p,n,c,col:rgb(colors[mat]||mat),shine,edge});
  }
  function box(x,y,z,dx,dy,dz,mat,shine=.25){
   const p=[[x-dx/2,y-dy/2,z-dz/2],[x+dx/2,y-dy/2,z-dz/2],[x+dx/2,y+dy/2,z-dz/2],[x-dx/2,y+dy/2,z-dz/2],[x-dx/2,y-dy/2,z+dz/2],[x+dx/2,y-dy/2,z+dz/2],[x+dx/2,y+dy/2,z+dz/2],[x-dx/2,y+dy/2,z+dz/2]];
   const n=Math.max(1,Math.ceil(dx/1.4));
   const surfaces=[[0,1,2,3],[4,7,6,5],[0,4,5,1],[3,2,6,7],[0,3,7,4],[1,5,6,2]];
   if(n===1){for(const ids of surfaces)face(ids.map(i=>p[i]),mat,[x,y,z],null,shine,true);return}
   // Subdivide long surfaces for more accurate painter depth ordering, without
   // introducing internal geometry or drawing lines across the trailer.
   for(let i=0;i<n;i++){
    const lo=x-dx/2+i*dx/n,hi=x-dx/2+(i+1)*dx/n;
    const subp=p.map(v=>[v[0]<x?lo:hi,v[1],v[2]]);
    for(const ids of surfaces.slice(0,4))face(ids.map(j=>subp[j]),mat,[x,y,z],null,shine,false);
    if(i===0)face(surfaces[4].map(j=>subp[j]),mat,[x,y,z],null,shine,true);
    if(i===n-1)face(surfaces[5].map(j=>subp[j]),mat,[x,y,z],null,shine,true);
   }
  }
  function extrude(profile,width,mat){
   const c=avg(profile.map(p=>[...p,0])),a=profile.map(p=>[...p,-width/2]),b=profile.map(p=>[...p,width/2]);
   face(a,mat,c,null,.45,true);face(b,mat,c,null,.45,true);
   for(let i=0;i<a.length;i++){let j=(i+1)%a.length;face([a[i],a[j],b[j],b[i]],mat,c,null,.46,true)}
  }
  function cyl(x,y,z,r,thick,mat,cap,segments=20,shine=.1){
   let a=[],b=[];for(let i=0;i<segments;i++){let t=i*TAU/segments;a.push([x+Math.cos(t)*r,y+Math.sin(t)*r,z-thick/2]);b.push([x+Math.cos(t)*r,y+Math.sin(t)*r,z+thick/2])}
   const center=[x,y,z];face(a,cap||mat,center,null,shine,true);face(b,cap||mat,center,null,shine,true);
   for(let i=0;i<segments;i++){let j=(i+1)%segments;face([a[i],a[j],b[j],b[i]],mat,center,null,shine,true)}
  }
  function wheel(x,side,wide=false){
   const z=side*1.0,w=wide?.58:.43,r=.64;
   cyl(x,.66,z,r,w,'tire','rubber',24,.06);
   cyl(x,.66,z+side*(w*.5+.014),.465,.038,'dark','rim',24,.48);
   cyl(x,.66,z+side*(w*.5+.046),.30,.033,'hub','hub',20,.5);
   cyl(x,.66,z+side*(w*.5+.074),.142,.044,'rim','rim',16,.6);
   for(let i=0;i<6;i++){const t=i*TAU/6;cyl(x+Math.cos(t)*.24,.66+Math.sin(t)*.24,z+side*(w*.5+.078),.043,.024,'dark','dark',6,.2)}
  }
  // Road tractor chassis, fifth wheel, steps, underbody and fenders.
  box(-4.35,1.03,0,5.22,.34,1.58,'frame');box(-4.10,1.28,0,4.6,.14,1.37,'metal');
  box(-3.05,1.49,0,1.12,.15,1.37,'dark');box(-5.15,.96,0,1.7,.45,1.5,'dark');
  for(const z of [-1,1]){box(-5.0,1.04,z,.96,.53,.45,'metal');box(-5.55,.89,z,.58,.10,.44,'rim');box(-5.55,1.05,z,.50,.09,.44,'trim')}
  // Aerodynamic cab with a sculpted nose profile rather than a rectangular box.
  extrude([[-7.15,.87],[-7.37,1.16],[-7.36,2.22],[-6.98,2.77],[-6.84,3.35],[-6.35,3.62],[-5.10,3.60],[-4.76,3.27],[-4.74,1.24],[-5.10,.87]],2.08,'cab');
  // A roof spoiler and lower bumper, integrated metallic details.
  box(-5.63,3.60,0,1.45,.13,2.0,'cabLight',.6);box(-7.29,1.03,0,.30,.28,2.17,'trim');box(-7.46,1.13,0,.09,.12,2.0,'rim',.6);
  // Windshield follows the sloped front. Side windows and door seams.
  const ws=[[-7.039,2.69,-.85],[-6.882,3.27,-.85],[-6.882,3.27,.85],[-7.039,2.69,.85]];
  face(ws,'glass',null,[-.95,.28,0],.8,true);
  face([[-7.052,2.82,-.69],[-6.927,3.18,-.69],[-6.927,3.18,.69],[-7.052,2.82,.69]],'wind',null,[-.95,.28,0],.65,true);
  box(-6.96,2.99,0,.035,.55,.04,'trim',.2);
  for(const side of [-1,1]){
   let z=side*1.047;
   face([[-6.94,2.54,z],[-6.82,3.25,z],[-5.56,3.25,z],[-5.48,2.54,z]],'glass',null,[0,0,side],.65,true);
   face([[-6.80,2.61,z+side*.008],[-6.73,3.15,z+side*.008],[-5.61,3.15,z+side*.008],[-5.57,2.61,z+side*.008]],'wind',null,[0,0,side],.5,true);
   box(-5.43,2.08,z,.035,1.15,.022,'trim');box(-5.78,2.10,z+side*.018,.26,.066,.055,'dark');
   box(-6.88,2.48,z+side*.19,.40,.07,.36,'dark');box(-7.05,2.56,z+side*.34,.23,.34,.15,'trim',.45);
   box(-6.37,1.62,z+side*.035,.93,.07,.07,'ice',.45);box(-5.77,1.34,z+side*.025,.28,.20,.045,'dark',.16);box(-5.23,1.29,z+side*.035,.16,.08,.065,'amber',.1);
  }
  // Black recessed grille, chrome ribs, split headlamps, front apron.
  box(-7.375,1.88,0,.045,.64,1.67,'grille',.1);
  for(let j=0;j<5;j++)box(-7.407,1.65+j*.113,0,.026,.045,1.57,'metal',.55);
  box(-7.425,2.17,0,.045,.10,.82,'rim',.55);
  for(const side of [-1,1]){box(-7.416,1.40,side*.74,.045,.22,.45,'glass');box(-7.447,1.42,side*.74,.018,.065,.40,'white',.5);box(-7.447,1.32,side*.84,.025,.05,.18,'amber',.3)}
  // Semi-trailer: dark titanium panels, bright trim, air suspension.
  box(1.46,1.34,0,11.17,.26,2.17,'frame');
  // Tile each non-overlapping trailer panel, including its inlaid stripe.
  // No decal intersecting a large face (which can disappear in painter rendering).
  const trailerStart=-4.09,trailerEnd=7.19,tiles=16;
  for(const side of [-1,1])for(let i=0;i<tiles;i++){
   const x=trailerStart+i*(trailerEnd-trailerStart)/tiles,xx=trailerStart+(i+1)*(trailerEnd-trailerStart)/tiles,z=side*1.09;
   const segment=(lo,hi,mat)=>face([[x,lo,z],[xx,lo,z],[xx,hi,z],[x,hi,z]],mat,null,[0,0,side],.4,false);
   const body=i%2?'panel':'#425e73';segment(1.43,2.06,body);segment(2.06,2.11,'ice');segment(2.11,3.81,body);
  }
  box(trailerStart,2.62,0,.05,2.38,2.18,'panel',.4);box(trailerEnd,2.62,0,.05,2.38,2.18,'panel',.4);
  box(1.55,3.84,0,11.35,.11,2.24,'panelLight',.5);box(1.55,1.45,0,11.38,.10,2.24,'rim',.45);
  for(const side of [-1,1]){
   let z=side*1.1;
   box(1.55,3.77,z,11.32,.08,.065,'metal',.4);box(1.55,1.56,z,11.32,.08,.065,'metal',.35);
   // Quiet panel seams, realistic tie-down points and a continuous ice-blue accent.
   for(let i=0;i<13;i++){const x=-3.77+i*.85;box(x,1.48,z+side*.038,.08,.065,.06,'dark')}
   box(-3.95,2.65,z,.10,2.16,.065,'rim',.45);box(7.10,2.65,z,.10,2.16,.065,'rim',.45);
   box(-1.93,.90,side*.73,.16,.90,.16,'frame');box(-1.93,.43,side*.73,.34,.10,.24,'metal');
   box(.5,.89,side*.97,3.9,.12,.15,'frame');box(.5,1.04,side*.97,3.9,.08,.12,'metal');
   for(let i=0;i<5;i++)box(-3.4+i*2.35,1.49,z+side*.066,.14,.07,.035,'amber',.25);
  }
  // Rear split doors and protected lamp units.
  box(7.23,2.64,0,.105,2.18,2.14,'trim',.44);
  box(7.30,2.64,0,.055,2.08,.04,'dark');for(const z of [-.78,-.29,.29,.78])box(7.31,2.64,z,.045,2.06,.065,'metal',.45);
  box(7.22,.94,0,.17,.20,2.25,'frame');box(7.32,.95,0,.13,.09,2.15,'rim');
  for(const side of [-1,1]){box(7.32,1.17,side*.83,.08,.17,.37,'red');box(7.37,1.17,side*.84,.03,.06,.32,'amber')}
  // Six axles, wheels with 3D rims and lug nuts.
  for(const x of [-6.25,-3.65,-2.36,3.72,4.99,6.27])for(const side of [-1,1])wheel(x,side,x!==-6.25);
  return faces;
 }
 const model=geometry();
 function projectModel(width,height,yaw,elevation=.32){
  const view=[Math.sin(yaw)*Math.cos(elevation),Math.sin(elevation),Math.cos(yaw)*Math.cos(elevation)],
        right=[Math.cos(yaw),0,-Math.sin(yaw)],up=cross(view,right),dist=26,
        scale=Math.min(width/17.2,height/8.4),center=[0,1.85,0];
  function project(v){const a=sub(v,center),d=dot(a,view),f=dist/(dist-d);return [width*.5+dot(a,right)*f*scale,height*.50-dot(a,up)*f*scale,d]}
  const visible=[];
  for(const f of model){
   const pos=sub(f.c,center),eye=view.map((v,i)=>v*dist-pos[i]);
   if(dot(f.n,eye)<=0)continue;
   const coords=f.p.map(project),depth=dot(pos,view);
   const light=unit([-.45,.89,.63]),viewDir=unit(eye),half=unit(light.map((v,i)=>v+viewDir[i]));
   const diffuse=Math.max(0,dot(f.n,light)),spec=Math.pow(Math.max(0,dot(f.n,half)),16)*f.shine;
   const ambient=.48+.48*diffuse+.12*Math.max(0,f.n[1]);const finish=f.col.map((v,i)=>Math.max(0,Math.min(255,Math.round(v*ambient+spec*(i===0?85:120)))));
   visible.push({coords,depth,finish,edge:f.edge,normal:f.n});
  }
  visible.sort((a,b)=>a.depth-b.depth);
  return {visible,project};
 }
 function createScene(canvas,options={}){
  const ctx=canvas.getContext('2d',{alpha:true});
  if(!ctx)throw Error('Canvas not supported');
  let yaw=-.68,target=-.68,active=true,performance=false,scheduled=0,last=0,drag=null,lastScroll=0;
  const motion=()=>performance||options.reducedMotion?.();
  const raf=options.raf||root.requestAnimationFrame?.bind(root)||((fn)=>setTimeout(()=>fn(Date.now()),33));
  const caf=options.caf||root.cancelAnimationFrame?.bind(root)||clearTimeout;
  function draw(){
   const rect=canvas.getBoundingClientRect(),w=Math.max(1,rect.width),h=Math.max(1,rect.height);if(w<2||h<2)return;
   const dpr=Math.min(performance?1:1.6,options.dpr?.()||1);
   if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}
   ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
   // Original studio floor: projected grid and soft contact shadow.
   const {visible,project}=projectModel(w,h,yaw);
   const line=(a,b,col,width=1)=>{const p=project(a),q=project(b);ctx.beginPath();ctx.moveTo(p[0],p[1]);ctx.lineTo(q[0],q[1]);ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke()};
   for(let x=-10;x<=10;x+=2)line([x,-.05,-7],[x,-.05,7],'rgba(161,203,227,.09)');
   for(let z=-6;z<=6;z+=2)line([-10,-.05,z],[10,-.05,z],'rgba(161,203,227,.09)');
   for(let i=0;i<8;i++){const p=[[-7.5-i*.08,-.035,-1.36-i*.12],[7.48+i*.08,-.035,-1.36-i*.12],[7.48+i*.08,-.035,1.36+i*.12],[-7.5-i*.08,-.035,1.36+i*.12]].map(project);ctx.beginPath();p.forEach((v,j)=>j?ctx.lineTo(v[0],v[1]):ctx.moveTo(v[0],v[1]));ctx.closePath();ctx.fillStyle='rgba(2,7,13,.055)';ctx.fill()}
   for(const f of visible){ctx.beginPath();f.coords.forEach((v,i)=>i?ctx.lineTo(v[0],v[1]):ctx.moveTo(v[0],v[1]));ctx.closePath();const ys=f.coords.map(p=>p[1]),low=Math.min(...ys),high=Math.max(...ys);
    if(high-low>34){
     const g=ctx.createLinearGradient(0,low,0,high),rgbc=k=>'rgb('+f.finish.map(v=>Math.min(255,Math.round(v*k))).join(',')+')';
     g.addColorStop(0,rgbc(1.12));g.addColorStop(.48,rgbc(1.02));g.addColorStop(1,rgbc(.86));ctx.fillStyle=g
    }else ctx.fillStyle='rgb('+f.finish.join(',')+')';
    ctx.fill();if(f.edge){ctx.strokeStyle='rgba(7,18,27,.18)';ctx.lineWidth=.45;ctx.stroke()}}
  }
  function tick(now){scheduled=0;if(!active)return;
   if(now-last<30&&!motion()){schedule();return}last=now;
   yaw=motion()?target:yaw+(target-yaw)*.22;
   if(Math.abs(target-yaw)<.002)yaw=target;
   draw();if(Math.abs(target-yaw)>.002)schedule();
  }
  function schedule(){if(active&&!scheduled){scheduled=raf(tick)}}
  function rotate(delta){if(!active)return;target+=delta;if(motion()){yaw=target;draw()}else schedule()}
  function stop(){if(scheduled){caf(scheduled);scheduled=0}}
  function setActive(v){active=!!v;if(!active)stop();else{lastScroll=options.scrollY?.()||0;schedule()}}
  function setPerformance(v){performance=!!v;if(active){stop();yaw=target;draw()}}
  function onScroll(y){if(!active)return;const diff=y-lastScroll;lastScroll=y;if(!motion()&&Math.abs(diff)>0)rotate(Math.max(-.6,Math.min(.6,diff*.0045)))}
  function reset(){target=-.68;if(active){if(motion()){yaw=target;draw()}else schedule()}}
  canvas.addEventListener('pointerdown',e=>{if(!active||e.button>0)return;drag={x:e.clientX,id:e.pointerId};canvas.setPointerCapture?.(e.pointerId)});
  canvas.addEventListener('pointermove',e=>{if(!drag||e.pointerId!==drag.id)return;let d=e.clientX-drag.x;drag.x=e.clientX;rotate(d*.012)});
  for(const name of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(name,()=>drag=null);
  canvas.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();rotate(e.key==='ArrowLeft'?-.25:.25)}});
  schedule();
  return {setActive,setPerformance,onScroll,rotate,reset,resize:schedule,render:draw,angle:()=>yaw,stop};
 }
 const api={geometry,projectModel,createScene};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;
 if(root)root.LFTruckModel=api;
})(typeof globalThis==='object'?globalThis:this);
