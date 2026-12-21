const fs=require('fs'),vm=require('vm'),assert=require('assert'),crypto=require('crypto');
const html=fs.readFileSync('ui.html','utf8');
class N{
 constructor(tag='div',cls='',text=''){this.tag=tag;this.className=cls;this.textContent=text;this.children=[];this.style={};this.dataset={};this.value='';this.classes=new Set(cls.split(' ').filter(Boolean));this.classList={add:x=>this.classes.add(x),remove:x=>this.classes.delete(x),toggle:(x,v)=>v?this.classes.add(x):this.classes.delete(x)}}
 append(...items){this.children.push(...items)}
 replaceChildren(...items){this.children=items}
 querySelector(q){return this.children.find(x=>q==='.nav-lock'&&x.className==='nav-lock')}
 get innerText(){return this.textContent+' '+this.children.map(c=>c.innerText||'').join(' ')}
}
const nodes=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],new N()]));
const nav=[...html.matchAll(/data-view="([^"]+)"/g)].map(x=>{let n=new N('button');n.dataset.view=x[1];return n});
const $=id=>nodes[id]||(nodes[id]=new N());
const store=new Map(),calls=[];
let view='dashboard',seq=0,lastResult=[],tgRows=[],tgPossible=[],active,atiLoaded=false,atiLoadRows=[],atiTruckRows=[],atiLoadSelected,atiGeneration=0,atiFilterVersion=0;
const document={documentElement:{dataset:{}},getElementById:$,querySelectorAll:()=>nav,addEventListener:()=>{}};
let context={document,window:{},localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},HTMLElement:N,Date,Math,Number,String,JSON,Array,Object,Set,URL,Blob,Uint8Array,atob,btoa,crypto:{randomUUID:()=>crypto.randomUUID()},setInterval:()=>{},setTimeout:()=>{},confirm:()=>true,$,el:(t,c,s)=>new N(t,c,s),notice:()=>{},api:async(path,data)=>{calls.push({path,data});return {ok:true}},state:()=>{},resetVerified:()=>{},clearTemplate:()=>{},clearATI:()=>{},view,seq,lastResult,tgRows,tgPossible,active,atiLoaded,atiLoadRows,atiTruckRows,atiLoadSelected,atiGeneration,atiFilterVersion};
context.change=v=>{if(context.window.LFSubscriptions.beforeChange(v))context.window.LFSubscriptions.show(v)};
vm.createContext(context);vm.runInContext(fs.readFileSync('subscriptions.js','utf8'),context);
const lf=context.window.LFSubscriptions,base={user:{id:'x',role:'user',username:'fixture',lang:'uz'},features:['ati'],status:'active',server_ms:Date.now(),subscription:{plan:'basic',started_ms:Date.now(),expires_ms:Date.now()+2592000000},plans:[{code:'trial',price:0},{code:'basic',price:29000},{code:'pro',price:49000}],payments:[],notifications:[],can_trial:false};
lf.update(base,{theme:'dark',lang:'uz'});lf.show('plans');
assert($('plansPanel').innerText.includes('29')&&$('plansPanel').innerText.includes('49'));
assert($('plansPanel').innerText.includes('Tavsiya etiladi'));
assert.equal(lf.beforeChange('cargo'),false);assert(!$('subOverlay').classes.has('hidden'));assert($('subDialog').innerText.includes('PRO'));
assert.equal(lf.beforeChange('atiLoads'),true);assert.equal(lf.beforeChange('subscriptionAdmin'),false);
$('themeToggle').onclick();assert.equal(document.documentElement.dataset.theme,'light');
lf.update({...base,user:{...base.user,lang:'ru'}});lf.show('plans');assert($('plansPanel').innerText.includes('Рекомендуем'));
lf.show('mySubscription');assert($('mySubscriptionPanel').innerText.includes('ATI BASIC'));
lf.update({...base,features:['ati','telegram','verified','pro'],subscription:{...base.subscription,plan:'trial'}});assert.equal(lf.beforeChange('cargo'),true);
lf.update({...base,features:[],status:'expired'});assert.equal(lf.beforeChange('atiLoads'),false);
console.log('Subscription UI fixture: pricing, BASIC locks, admin navigation guard, UZ/RU, dark/light and expiration OK');
