const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('ui.html','utf8');
assert(/<select id="atiTruckBody">/.test(html),'Kuzov native single select');
class N{
 constructor(tag='div'){this.tag=tag;this.children=[];this.value='';this.textContent='';this.checked=false;this.disabled=false;this.style={};this.classes=new Set();this.classList={add:(x)=>this.classes.add(x),remove:(x)=>this.classes.delete(x),toggle:(x,v)=>v?this.classes.add(x):this.classes.delete(x)};}
 append(...xs){for(const x of xs){x.parentNode=this;this.children.push(x)}}
 replaceChildren(...xs){this.children=[];this.append(...xs)}
 querySelectorAll(q){return this.children.flatMap(c=>[...(q==='input:checked'&&c.tag==='input'&&c.checked?[c]:[]),...c.querySelectorAll(q)])}
 querySelector(q){return this.children.find(x=>x.value==='matched')}
 remove(){if(this.parentNode)this.parentNode.children=this.parentNode.children.filter(x=>x!==this)}
 get options(){return this.children}
 get selectedOptions(){return this.children.filter(x=>x.value===this.value)}
 get firstChild(){return this.children[0]}
 setAttribute(){}
}
const nodes=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new N()]));
const calls=[];const copied=[];const cargoId='d3750153-1275-47b0-80f2-60ea787c35a2';const row={id:cargoId,kind:'cargo',card_url:'https://loads.ati.su/loadinfo/'+cargoId,cargo_number:'12345',origin:{id:1,type:2,name:'Минск',country:'BY'},dest:{id:2,type:2,name:'Ташкент',country:'UZ'},cargo:'test',score:4.9,body_ids:[7],bodies:['Tent'],updated:'1',weight:22,volume:82,date:'2026-12-21 – 2026-12-22',trucks_count:2,prepayment:50,temp_from:2,temp_to:4,rate:'240000 RUB',display_rate:'≈ 3 000.00 USD (240 000 RUB)',fx_note:'CBU · 2026-12-17',contact_ids:[1]};
let unmatched=false,paged=false;const region={id:77,type:1,name:'Московская область',country:'RU',country_name:'Россия',region:'Московская область'};const city={id:88,type:2,name:'Москва',country:'RU',country_name:'Россия'};
const document={getElementById:i=>{assert(nodes[i],i);return nodes[i]},createElement:t=>new N(t),querySelectorAll:()=>[]};
const context={document,console,Date,JSON,Number,String,Array,Set,Math,AbortController,clearTimeout,setTimeout,navigator:{clipboard:{writeText:async x=>copied.push(x)}},confirm:()=>true,
fetch:async(path,opt)=>{const q=opt?.body?JSON.parse(opt.body):{};calls.push(q);let data=q.action==='suggest'?{cities:[region,city],cached:!!q.local_only}:q.action==='catalog'?{bodies:[{id:7,name:'тентованный'},{id:8,name:'рефрижератор'}]}:q.action==='start_loads'?{scanning:true}:q.action==='contact'?{contact:'Fixture phone',status:'available'}:q.action==='poll_loads'?{rows:unmatched?[]:[row],other_rows:unmatched?[row]:[],other_count:unmatched?1:0,verified_total:paged?125:1,filtered_count:unmatched?0:paged?125:1,ui_page:paged?q.ui_page:1,ui_pages:paged?3:1,route_counts:[{origin:'BY',dest:'UZ',count:1}],updated:1,scanning:true,status:{code:'loading',message:'loading'},scanned:100,total:2610,rejections:{}}:{};
 return {ok:true,json:async()=>data}}};
vm.createContext(context);
let script=html.split('<script>')[1].split('</script>')[0].replace(/state\(\)\.then\(\(\)=>\{change\(view\)[\s\S]*$/,'');
vm.runInContext(script,context);
(async()=>{await vm.runInContext("lastState={ati:{configured:true}};view='atiLoads';getATIBodies()",context);
nodes.atiTruckBody.value='7';assert.deepEqual(Array.from(vm.runInContext('truckBodyIds()',context)),[7]);
nodes.atiTruckBody.value='8';assert.deepEqual(Array.from(vm.runInContext('truckBodyIds()',context)),[8]);
vm.runInContext('setTruckBodyForCargo([7,8])',context);assert.deepEqual(Array.from(vm.runInContext('truckBodyIds()',context)),[7,8]);
await vm.runInContext("loadATI('refresh')",context);assert(calls.some(q=>q.action==='start_loads'));assert(calls.some(q=>q.action==='poll_loads'));assert.equal(nodes.atiLoadList.children.length,1);
assert(nodes.atiLoadList.children[0].children[1].children[0].textContent.includes('3 000.00 USD'));
nodes.atiLoadList.children[0].onclick();assert(nodes.atiLoadDetail.children.length>4);
assert(nodes.atiLoadDetail.children.some(x=>x.textContent.includes('240 000 RUB')));
const detailChildren=nodes.atiLoadDetail.children.flatMap(x=>[x,...x.children]);
const card=detailChildren.find(x=>x.textContent==='ATI’da yukni ochish ↗');
assert(card);assert.equal(card.href,row.card_url);assert.equal(card.target,'_blank');assert.equal(card.rel,'noopener noreferrer');
assert.equal(vm.runInContext("validCargoCard('https://unrelated.example/loadinfo/not-a-uuid')",context),false);
assert.equal(vm.runInContext("validCargoCard('https://loads.ati.su/loadinfo/'+ '"+cargoId+"'+'?token=oops')",context),false);
const tpl=detailChildren.find(x=>x.textContent==='Shablon qilish');assert(tpl);tpl.onclick();
assert(!nodes.templatesPanel.classes.has('hidden'));assert(nodes.atiLoadsPanel.classes.has('hidden'));
assert(nodes.templateOutput.value.includes('🇧🇾 Минск ➜ 🇺🇿 Ташкент'));
assert(nodes.templateOutput.value.includes('21.12.2026 – 22.12.2026'));
assert(nodes.templateOutput.value.includes('3 000.00 USD'));
assert(nodes.templateOutput.value.includes('Кол-во машин: 2'));
assert(nodes.templateOutput.value.includes('Аванс: 50%'));
assert(nodes.templateOutput.value.includes('+2 … +4'));
assert(!nodes.templateOutput.value.includes('Fixture phone'));
assert(!nodes.templateOutput.value.includes('loads.ati.su'));
assert.equal(nodes.templateSourceLink.href,row.card_url);
nodes.templateOriginalRate.onclick();assert(nodes.templateOutput.value.includes('240000 RUB'));assert(!nodes.templateOutput.value.includes('3 000.00 USD'));
nodes.templateUsdRate.onclick();assert(nodes.templateOutput.value.includes('3 000.00 USD'));
nodes.templateContact.value='@dispatch_example';nodes.templateContact.oninput();assert(nodes.templateOutput.value.includes('@dispatch_example'));
nodes.templateLang.value='uz';nodes.templateLang.onchange();assert(nodes.templateOutput.value.includes('Yuk: test'));
await nodes.templateCopy.onclick();assert.equal(copied[0],nodes.templateOutput.value);
assert.equal(nodes.templateCopyStatus.textContent,'Nusxalandi ✓');
nodes.templateLang.value='ru';nodes.templateLang.onchange();
nodes.templateBack.onclick();assert(!nodes.atiLoadsPanel.classes.has('hidden'));assert(nodes.templatesPanel.classes.has('hidden'));

vm.runInContext("updateFX({available:true,rub_per_usd:'80',date:'2026-12-17',status:'ok'})",context);
assert(nodes.fxStatus.textContent.includes('CBU'));
await new Promise(r=>setTimeout(r,20));assert(calls.some(q=>q.action==='contact'&&q.id===cargoId));
unmatched=true;await vm.runInContext("pollATI(true)",context);
assert.equal(nodes.atiResultCount.textContent,'0 ta mos');
assert(!nodes.atiLoadList.children.some(x=>x.tag==='div'&&x.children.some(c=>c.textContent==='Boshqa tekshirilgan yuklar')));assert.equal(vm.runInContext('atiLoadRows.length',context),0);
assert(nodes.atiRoutesInfo.textContent.includes('BY → UZ'));
unmatched=false;await vm.runInContext("pollATI(true)",context);
paged=true;await vm.runInContext("pollATI(true)",context);
assert.equal(nodes.atiResultCount.textContent,'125 ta mos');
assert.equal(nodes.atiLocalNext.disabled,false);assert.equal(nodes.atiLocalPrev.disabled,true);
nodes.atiLocalNext.onclick();await new Promise(r=>setTimeout(r,20));
assert(calls.some(q=>q.action==='poll_loads'&&q.ui_page===2&&q.ui_size===60));
assert.equal(nodes.atiLocalPageInfo.textContent,'Sahifa 2 / 3');paged=false;

vm.runInContext("showLoading();overlayProgress({scanning:true,rows:[],received:200,scanned:100,total:2621,elapsed:15,eta:378,phase:'Geografiya'})",context);
assert(!nodes.fullLoading.classes.has('hidden'));assert.equal(nodes.fullElapsed.textContent,'00:15');assert.equal(nodes.fullETA.textContent,'≈ 06:18');
vm.runInContext('hideLoading()',context);assert(nodes.fullLoading.classes.has('hidden'));
nodes.atiLoadWeightMin.value='20';nodes.atiLoadFrom.value='moskva ob';
nodes.atiLoadFrom.oninput();assert.equal(nodes.atiResultCount.textContent,'—');assert.equal(vm.runInContext('atiLoadRows.length',context),0);
assert.equal(vm.runInContext('routeReady()',context),false);
await vm.runInContext("requestPlaces(picker('load','from'))",context);
assert(calls.some(q=>q.action==='suggest'&&q.query==='moskva ob'&&q.local_only));
assert.equal(nodes.atiLoadFromChoice.children[0].children[0].textContent,'Московская область');
nodes.atiLoadFromChoice.children[0].onclick();
await new Promise(r=>setTimeout(r,20));
assert.equal(nodes.atiLoadFrom.value,'Московская область');
assert(calls.some(q=>q.action==='poll_loads'&&q.origin==='Московская область'&&q.origin_center.id===77&&q.origin_center.type===1&&q.weight_min==='20'));
assert(nodes.atiLoadFromChoice.classes.has('hidden'));
nodes.atiLoadFrom.value='moskvaa';nodes.atiLoadFrom.oninput();
assert.equal(vm.runInContext('atiLoadCenters.from',context),null);
const before=calls.filter(q=>q.action==='poll_loads').length;await vm.runInContext('pollATI(true)',context);assert.equal(calls.filter(q=>q.action==='poll_loads').length,before);
vm.runInContext("stopPlaces(picker('load','from'))",context);
nodes.atiTruckFrom.value='moskva ob';nodes.atiTruckFrom.oninput();
await vm.runInContext("requestPlaces(picker('truck','from'))",context);
nodes.atiFromChoice.children[0].onclick();
assert.equal(vm.runInContext('getTruckQuery(1).from_id',context),77);
assert.equal(vm.runInContext('getTruckQuery(1).from_type',context),1);
await vm.runInContext("openTemplate({kind:'cargo',origin:'Москва',dest:'Ташкент',bodies:['tent'],weight:20,volume:82,phone:'SOURCE-ONLY',text:'Raw SOURCE-ONLY',rate:'4000 USD',link:'https://t.me/test/1'},'tg')",context);
assert(nodes.templateOutput.value.includes('Тент'));
assert(!nodes.templateOutput.value.includes('SOURCE-ONLY'));
assert(nodes.templateOutput.value.includes('@dispatch_example'));
assert.equal(nodes.templateCargo.value,'');
assert.equal(nodes.templateDate.value,'');
nodes.templateNew.onclick();assert.equal(nodes.templateOutput.value,'');assert(nodes.templateCopy.disabled);
vm.runInContext("openTemplate("+JSON.stringify(row)+",'ati');clearATI()",context);
assert.equal(nodes.templateOutput.value,'');assert(nodes.templateSourceLink.classes.has('hidden'));assert(nodes.templateCopy.disabled);
// New dashboard, grouped navigation, separate verified cache and price rows.
vm.runInContext("lastState={ati:{configured:true,cached_loads:3,loads:{code:'ok'},trucks:{code:'forbidden'}},cargos:17,trucks:8,groups_count:4,status:'Ulandi'};change('dashboard')",context);
assert.equal(nodes.dashVerifiedCount.textContent,'3');assert.equal(nodes.dashCargoCount.textContent,'17');
assert(!nodes.dashboardPanel.classes.has('hidden'));assert(nodes.atiLoadsPanel.classes.has('hidden'));
vm.runInContext("change('atiVerified')",context);await new Promise(r=>setTimeout(r,20));
assert(!nodes.atiVerifiedPanel.classes.has('hidden'));assert(nodes.atiLoadsPanel.classes.has('hidden'));
assert(calls.some(q=>q.action==='poll_loads'&&q.scope==='all'&&'verified_keyword' in q&&!('origin' in q)));
assert.equal(nodes.verifiedList.children.length,1);
nodes.verifiedList.children[0].onclick();assert.equal(vm.runInContext('verifiedSelected',context),cargoId);
assert(nodes.verifiedDetail.children.length>4);
await new Promise(r=>setTimeout(r,20));
const price=vm.runInContext("priceNode({price_cards:[{label:'QQS bilan',amount:'150 000',currency:'RUB',usd:'1 875.00',per_km:'196.85',usd_per_km:'2.46'}],prepayment:80,payment_mode:'on-unloading',payment_type:'with-bargaining'})",context);
assert.equal(price.children[0].children[0].children[0].textContent,'≈ $1 875.00');
assert.equal(price.children[0].children[1].textContent,'150 000 RUB');
assert.equal(price.children[0].children[2].children[0].textContent,'196,85 RUB/km');
assert(price.children[1].children.some(n=>n.textContent==='Avans 80%'));
assert(price.children[1].children.some(n=>n.textContent==='Tushirishda to‘lov'));
assert(price.children[1].children.some(n=>n.textContent==='Savdolashish mumkin'));
vm.runInContext("clearATI()",context);assert.equal(nodes.verifiedCount.textContent,'0 ta');
console.log('UI fixture: native Tent/Ref selection, multiple cargo types, start/poll, strict route + autocomplete, automatic contact, currency display, live filter, official card, editable template, copy, source privacy, dashboard, verified tab, price cards OK');
})().catch(e=>{console.error(e);process.exit(1)})
