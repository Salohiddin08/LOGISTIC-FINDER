const assert=require('node:assert/strict');
const fs=require('node:fs');
const model=require('./truck_scene.js');
const html=fs.readFileSync('ui.html','utf8');
assert(html.includes(fs.readFileSync('truck_scene.js','utf8')),'Packaged scene must match source geometry');
const faces=model.geometry();assert(faces.length>1000);for(const f of faces){assert(f.p.every(p=>p.length===3&&p.every(Number.isFinite)));assert(f.n.every(Number.isFinite))}
for(let i=0;i<=12;i++){const {visible,project}=model.projectModel(800,480,i*Math.PI/6);assert(visible.length>400);assert(visible.every(f=>f.coords.every(p=>p.every(Number.isFinite))));assert(project([0,0,0]).every(Number.isFinite))}
let draws=0,id=0,active=new Map(),listeners={};const noop=()=>{};
const ctx={setTransform:noop,clearRect:()=>draws++,beginPath:noop,moveTo:noop,lineTo:noop,closePath:noop,fill:noop,stroke:noop,createLinearGradient:()=>({addColorStop:noop})};
const canvas={width:0,height:0,getContext:()=>ctx,getBoundingClientRect:()=>({width:800,height:480}),addEventListener:(n,f)=>listeners[n]=f};
const scene=model.createScene(canvas,{raf:f=>{active.set(++id,f);return id},caf:i=>active.delete(i),dpr:()=>1,scrollY:()=>0});
scene.setPerformance(true);assert(draws>0);
let a=scene.angle();scene.onScroll(100);assert.equal(scene.angle(),a,'Performance mode stops scroll rotation');
scene.rotate(.35);assert(scene.angle()>a);
scene.setActive(false);let n=draws;scene.onScroll(300);scene.rotate(1);assert.equal(draws,n);assert.equal(active.size,0);
scene.setActive(true);scene.setPerformance(false);scene.onScroll(100);assert(active.size>0);
scene.setActive(false);assert.equal(active.size,0,'Hidden page cancels active frame');
console.log('3D geometry, 360-degree projection, performance controls, scroll and hidden-page cancellation OK');
