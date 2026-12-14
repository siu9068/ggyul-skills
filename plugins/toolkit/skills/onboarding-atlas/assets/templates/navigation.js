/* ---------- assemble ---------- */
var ORDER=['takeaways','purpose','system','roles','screens','process','states','flows','data','api','codemap','runbook','pitfalls','glossary','quiz','unknowns'];
var GROUP={takeaways:'gBig',purpose:'gBig',system:'gBig',roles:'gWork',screens:'gWork',process:'gWork',states:'gWork',flows:'gTech',data:'gTech',api:'gTech',codemap:'gTech',runbook:'gTech',pitfalls:'gEnd',glossary:'gEnd',quiz:'gEnd',unknowns:'gEnd'};
var RENDER={process:secProcess,takeaways:secTakeaways,purpose:secPurpose,system:secSystem,flows:secFlows,screens:secScreens,roles:secRoles,data:secData,states:secStates,api:secApi,pitfalls:secPitfalls,codemap:secCodemap,runbook:secRunbook,glossary:secGlossary,quiz:secQuiz,unknowns:secUnknowns};
var extras=D.extra||[];
function title(id){var x=D[id];if(id==='unknowns'&&!(x&&x.length))return T.review;if(x&&x.title)return x.title;for(var i=0;i<extras.length;i++)if(extras[i].id===id)return extras[i].title;return T[id]||id;}
function present(id){var x=D[id];if(id==='unknowns')return !!(x&&x.length)||!!(D.coverage&&(D.coverage.how||D.coverage.audit))||ORDER.some(function(k){return D[k]&&D[k].skip;})||!!((D.coverage||{}).omitted||[]).length;return Array.isArray(x)?x.length>0:has(x);}
var plan=[];
ORDER.forEach(function(id){extras.forEach(function(x){if(x.before===id)plan.push(x.id);});if(present(id))plan.push(id);});
extras.forEach(function(x){if(plan.indexOf(x.id)<0)plan.splice(Math.max(0,plan.indexOf('glossary')),0,x.id);});
function stats(){var o=[];
  if(has(D.system))o.push([D.system.nodes.length,T.sNodes,'system']);
  if(has(D.screens))o.push([D.screens.items.filter(function(x){return !x.group;}).length,D.screens.unit||T.sScreens,'screens']);
  if(has(D.roles))o.push([D.roles.roles.length,T.sRoles,'roles']);
  if(has(D.data))o.push([D.data.clusters.reduce(function(a,c){return a+c.tables.length;},0),T.sTables,'data']);
  if(has(D.states))o.push([D.states.items.length,T.sStates,'states']);
  if(has(D.api))o.push([D.api.items.length,D.api.unit||T.sApi,'api']);return o;}
var g=0,c=0;(function walk(x){if(Array.isArray(x))x.forEach(walk);else if(x&&typeof x==='object'){if(x.inferred===true)g++;else if(x.evidence&&x.evidence.length)c++;for(var k in x)if(k[0]!=='_')walk(x[k]);}})(D);
var m=D.meta||{};
var hero=h('header',{class:'hero',id:'top'},h('h1',null,m.project),h('p',{class:'one'},rich(m.oneLiner)),
  m.stack&&h('div',{class:'chips'},m.stack.map(function(x){return h('span',{class:'chip'},x);})),
  h('div',{class:'stats'},stats().map(function(x){return h('a',{class:'stat',href:'#'+x[2]},h('b',null,String(x[0])),h('span',null,x[1]));})),
  h('div',{class:'legend'},g&&h('span',{class:'lg lg-guess'},T.marked+' '+g+'/'+(g+c)+' ('+Math.round(g/(g+c)*100)+'%)'),h('span',{class:'lg lg-key'},T.keyLegend)),
  h('p',{class:'meta'},[m.repo,m.commit&&'@'+m.commit,m.generatedAt].filter(Boolean).join(' · ')));
var main=h('main',null,only&&only!=='top'?null:hero),links=[],navItems=[],secs={},grp=null;
plan.forEach(function(id,i){
  var gk=GROUP[id]||grp;if(gk!==grp){grp=gk;navItems.push(h('p',{class:'nav-g'},T[gk]));}
  var a=h('a',{href:'#'+id,'data-s':id},h('span',null,String(i+1)),title(id));links.push(a);navItems.push(a);
  if(only&&only!==id)return;
  var x=D[id],ex=extras.filter(function(e){return e.id===id;})[0],d=ex||(Array.isArray(x)?{}:x),body;
  body=ex?secExtra(ex):RENDER[id](x);
  var pv=plan[i-1],nx=plan[i+1];
  secs[id]=h('section',{class:'sec reveal',id:id},h('div',{class:'sec-head'},h('h2',null,title(id)),guess(d)),points(d),d.key&&h('div',{class:'callout'},h('p',null,rich(d.key))),body,d.lead&&h('p',{class:'hint'},rich(d.lead)),
    !only&&h('nav',{class:'pager'},pv&&h('a',{href:'#'+pv},'← '+title(pv)),nx&&h('a',{class:'nx',href:'#'+nx},title(nx)+' →')));
  main.append(secs[id]);
});
var bar=h('i'),prog=h('p',{class:'nav-p'});
var nav=h('nav',{class:'nav','aria-label':T.atlas},tg('nav-tg','nav-off',T.navOff,T.navOn),h('p',{class:'nav-t'},m.project),prog,h('div',{class:'nav-bar'},bar),navItems,
  h('button',{class:'theme',type:'button',onclick:function(){var dark=root.dataset.theme==='dark';root.dataset.theme=dark?'light':'dark';}},'◐ '+T.theme));
if(only)document.body.classList.add('only');
else ['nav-off','side-off'].forEach(function(k){try{if(localStorage.getItem('atlas.'+k))document.body.classList.add(k);}catch(e){}});
if(!root.dataset.theme)root.dataset.theme=matchMedia('(prefers-color-scheme: dark)').matches&&!only?'dark':'light';
document.body.append(h('div',{class:'frame'},nav,main),scrim,drawer,gdlg);

var seen={},cur=null,from=null,back=null,backBtn=h('button',{class:'back',type:'button',hidden:true,onclick:function(){location.hash='#'+back;}});
document.body.append(backBtn);
/* following a link inside a section or its drawer (not the pager or the side menu) remembers where it came from */
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href^="#"]');if(a&&!a.closest('.pager')&&(a.closest('.sec')||a.closest('.drawer'))&&a.getAttribute('href').slice(1)!==cur)from=cur;});
function tick(){var n=Object.keys(seen).length;bar.style.width=(links.length?n/links.length*100:0)+'%';prog.textContent=n+' / '+links.length+' '+T.progress;}
tick();
/* one section on screen at a time; the hash names it, so links, back and forward all work */
function view(id){
  if(!secs[id])id=plan[0];unfull();
  back=from&&from!==id?from:null;from=null;cur=id;backBtn.hidden=!back;if(back)backBtn.textContent='← '+T.backTo+title(back);
  plan.forEach(function(k){secs[k].hidden=k!==id;});hero.hidden=id!==plan[0];
  secs[id].classList.add('in');secs[id].classList.remove('play');void secs[id].offsetWidth;secs[id].classList.add('play');seen[id]=1;shut();
  links.forEach(function(a){a.classList.toggle('cur',a.dataset.s===id);if(seen[a.dataset.s])a.classList.add('seen');});
  tick();window.scrollTo(0,0);
}
if(only)main.querySelectorAll('.sec').forEach(function(x){x.classList.add('in');});
else{window.addEventListener('hashchange',function(){view(location.hash.slice(1));});view(location.hash.slice(1));}
root.dataset.sections=plan.join(',');
function mh(){root.dataset.h=Math.ceil(document.documentElement.scrollHeight);}mh();setTimeout(mh,300);window.addEventListener('load',mh);
