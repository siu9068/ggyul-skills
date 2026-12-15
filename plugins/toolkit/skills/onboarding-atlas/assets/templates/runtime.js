var D=JSON.parse(document.getElementById('atlas-data').textContent);
var LANG={
ko:{atlas:'온보딩 지도',remember:'이것만 기억',key:'핵심',guess:'추정',unknown:'미확인',marked:'근거 또는 추정을 표시한 항목 중 추정',keyLegend:'꼭 알아야 하는 것',evidence:'근거',noEv:'근거 코드를 명시하지 않은 추정이다.',close:'닫기',more:'자세히',
 takeaways:'꼭 기억할 것',purpose:'왜 만들었나',system:'시스템 구성',flows:'데이터 흐름',screens:'화면 구조',roles:'권한',data:'데이터 모델',states:'상태 변화',api:'API 전체 목록',codemap:'코드 지도',runbook:'실행과 배포',pitfalls:'조심할 것',glossary:'용어 사전',quiz:'이해도 확인',unknowns:'아직 모르는 것',review:'조사와 검증',
 sNodes:'구성 요소',sScreens:'화면',sRoles:'역할',sTables:'테이블',sStates:'상태 흐름',sApi:'API',
 users:'누가 쓰나',story:'한 사례로 보는 흐름',step:'단계',sender:'보낸 곳',receiver:'받은 곳',effect:'처리와 결과',tapNode:'선 색은 출발한 상자를 따른다. 상자에 마우스를 올리면 그 상자의 선만 남고, 누르면 설명과 근거 코드가 나온다.',conn:'연결',prev:'이전',next:'다음',playMap:'시스템 지도 위에서 한 단계씩 보기',play:'자동 재생',stop:'멈춤',example:'예시',payload:'오가는 데이터',
 all:'전체',everyone:'누구나',tapScreen:'화면을 누르면 오른쪽에 구성이 나온다. 역할을 고르면 그 역할이 갈 수 있는 화면만 남는다.',canSee:'볼 수 있는 역할',
 action:'할 수 있는 일',tapRole:'역할을 누르면 그 열이 강조된다. △는 조건이 붙는다.',
 tables:'테이블',tapTable:'화살표는 여러 행 쪽 테이블에서 그 행이 가리키는 테이블로 간다. N:1이 아닌 관계만 선에 적었다. 점선 상자는 연결된 다른 영역이다. 상자에 마우스를 올리면 다른 영역으로 가는 선이 나타나고, 점선 상자를 누르면 그 영역으로 간다. 테이블 이름을 누르면 모든 컬럼의 뜻과 예시 데이터가 나온다.',col:'컬럼',type:'타입',meaning:'뜻',sample:'예시 데이터 한 줄',rels:'다른 테이블과의 관계',
 now:'지금 상태',canHappen:'여기서 일어날 수 있는 일',terminal:'끝 상태다. 여기서 더 진행하지 않는다.',reset:'처음으로',tapState:'아래 버튼을 눌러 상태를 직접 옮겨 본다. 상태를 눌러 그 지점에서 시작할 수도 있다.',by:'누가',
 filter:'검색',method:'메서드',path:'경로',desc:'설명',who:'권한',folders:'폴더와 파일',tasks:'이럴 땐 여기를 연다',open:'열 파일',
 local:'내 컴퓨터에서 실행',env:'환경 변수',deploy:'배포 과정',name:'이름',required:'필수',copy:'복사',copied:'복사됨',
 qOf:'문제',result:'결과',pass:'정답률이 90% 이상이다.',retry:'틀린 문제의 섹션을 다시 보고 한 번 더 풀어 본다.',again:'다시 풀기',goSec:'해당 섹션 보기',nextQ:'다음 문제',
 ask:'물어볼 사람',audit:'코드와 다시 대조한 결과',spot:'무작위 표본 대조',tapScreen0:'항목을 누르면 오른쪽에 구성이 나온다.',tapTable1:'화살표는 여러 행 쪽 테이블에서 그 행이 가리키는 테이블로 간다. N:1이 아닌 관계만 선에 적었다. 테이블 이름을 누르면 모든 컬럼의 뜻과 예시 데이터가 나온다.',impact:'그래서',repro:'직접 재현함',readOnly:'코드에서 읽음',ran:'실행 확인',failed:'실행 실패',unverified:'실행 안 해 봄',how:'개수를 센 방법',tapAction:'행을 누르면 조건과 근거 코드가 나온다.',outcome:'결과',tapCard:'항목을 누르면 자세한 설명과 근거가 나온다.',tapApi:'경로를 누르면 근거 코드가 나온다.',omitted:'이 문서에서 줄인 것',na:'생략한 섹션',theme:'밝게 / 어둡게',backTo:'돌아가기: ',progress:'읽은 섹션',
 process:'업무 플로우',gate:'요청 하나가 거치는 권한 검사',entry:'진입',before:'먼저:',detail:'자세히',flowG:'업무 흐름',mechG:'공통 메커니즘',thisFlow:'이 흐름',mainPath:'본 흐름',beforeG:'먼저 거치는 단계',insideG:'안에서 쓰는 단계',usedBy:'이 단계를 쓰는 흐름',showEv:'근거 코드',colsN:'개 컬럼 보기',tapChart:'상자를 누르면 설명과 근거가 나온다.',gBig:'큰 그림',gWork:'사람과 업무',gTech:'데이터와 코드',gEnd:'정리',yes:'가능',cond:'조건 있음',no:'불가',findTable:'테이블 이름 찾기',other:'기타',roundN:'회차',unitsN:'단위',blockN:'차단',rejN:'기각',passN:'통과',full:'⛶ 전체 화면',terms:'용어',fullX:'✕ 닫기',navOff:'« 메뉴 접기',navOn:'»',sideOff:'« 목록 접기',sideOn:'»'},
en:{atlas:'Onboarding atlas',remember:'Remember',key:'Key',guess:'inferred',unknown:'unknown',marked:'Inferred among items with a source or inference label',keyLegend:'Must know',evidence:'Evidence',noEv:'Inferred without a code reference.',close:'Close',more:'Details',
 takeaways:'Must know',purpose:'Why it exists',system:'System',flows:'Data flow',screens:'Screens',roles:'Permissions',data:'Data model',states:'State changes',api:'Full API list',codemap:'Code map',runbook:'Run and deploy',pitfalls:'Watch out',glossary:'Glossary',quiz:'Check yourself',unknowns:'Still unknown',review:'Survey and review',
 sNodes:'components',sScreens:'screens',sRoles:'roles',sTables:'tables',sStates:'state flows',sApi:'endpoints',
 users:'Who uses it',story:'One example, step by step',step:'Step',sender:'From',receiver:'To',effect:'What happens',tapNode:'A line takes the colour of the box it leaves. Hover a box to keep only its lines; click it for its description and evidence.',conn:'Connections',prev:'Back',next:'Next',playMap:'Step through it on the system map',play:'Autoplay',stop:'Stop',example:'Example',payload:'Data in transit',
 all:'All',everyone:'everyone',tapScreen:'Click a screen to see its layout. Pick a role to keep only the screens it can reach.',canSee:'Roles that can see it',
 action:'Action',tapRole:'Click a role to highlight its column. △ means conditional.',
 tables:'tables',tapTable:'An arrow runs from the many side to the table it points at; only relations other than N:1 are labelled. A dashed box is a linked area: hover a box to see the lines to other areas, click a dashed box to go there. Click a table name for every column and a sample row.',col:'Column',type:'Type',meaning:'Meaning',sample:'One sample row',rels:'Relations',
 now:'Current state',canHappen:'What can happen from here',terminal:'Terminal state. Nothing happens after this.',reset:'Restart',tapState:'Use the buttons below to move through the states. Click a state to start from it.',by:'by',
 filter:'Search',method:'Method',path:'Path',desc:'Description',who:'Roles',folders:'Folders and files',tasks:'When you want to...',open:'Open',
 local:'Run locally',env:'Environment variables',deploy:'Deploy pipeline',name:'Name',required:'required',copy:'copy',copied:'copied',
 qOf:'Question',result:'Result',pass:'At least 90% correct.',retry:'Reread the sections you missed and try again.',again:'Retry',goSec:'Go to section',nextQ:'Next',
 ask:'Ask',audit:'Re-checked against the code',spot:'Random sample check',tapScreen0:'Click an item to see its layout.',tapTable1:'An arrow runs from the many side to the table it points at; only relations other than N:1 are labelled. Click a table name for every column and a sample row.',impact:'So',repro:'reproduced',readOnly:'read in code',ran:'ran ok',failed:'failed',unverified:'not run',how:'How things were counted',tapAction:'Click a row for its conditions and evidence.',outcome:'Result',tapCard:'Click an item for the full story and its evidence.',tapApi:'Click a path for its evidence.',omitted:'Left out of this document',na:'Skipped sections',theme:'Light / dark',backTo:'Back to ',progress:'sections read',
 process:'Business flows',gate:'Checks every request passes',entry:'Entry',before:'First:',detail:'Details',flowG:'Business flows',mechG:'Shared mechanisms',thisFlow:'This flow',mainPath:'Main path',beforeG:'Runs before it',insideG:'Used inside it',usedBy:'Flows that use this',showEv:'Source',colsN:' columns',tapChart:'Click a box for its description and evidence.',gBig:'BIG PICTURE',gWork:'PEOPLE AND WORK',gTech:'DATA AND CODE',gEnd:'WRAP UP',yes:'allowed',cond:'with a condition',no:'not allowed',findTable:'Find a table',other:'Other',roundN:'. round',unitsN:'units',blockN:'blocking',rejN:'rejected',passN:'passed',full:'⛶ Full view',terms:'Terms',fullX:'✕ Close',navOff:'« Hide menu',navOn:'»',sideOff:'« Hide list',sideOn:'»'}};
var T=LANG[(D.meta||{}).lang]||LANG.ko;
var Q=new URLSearchParams(location.search),only=Q.get('only'),tab=+Q.get('tab')||0;
var calm=matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- dom helpers ---------- */
function add(e,c){if(c==null||c===false||c===''||c===0)return;if(Array.isArray(c))c.forEach(function(x){add(e,x);});else e.append(c.nodeType?c:String(c));}
function h(tag,a){var e=document.createElement(tag),k,v,i;if(a)for(k in a){v=a[k];if(v==null||v===false)continue;if(k==='class')e.className=v;else if(k.slice(0,2)==='on')e.addEventListener(k.slice(2),v);else e.setAttribute(k,v===true?'':v);}for(i=2;i<arguments.length;i++)add(e,arguments[i]);return e;}
function fill(e){e.textContent='';for(var i=1;i<arguments.length;i++)add(e,arguments[i]);if(zOpen&&!zOpen.isConnected){zOpen=null;document.body.classList.remove('z-open');}return e;} /* a redrawn view drops its full view */
function s(tag,a){var e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(var k in a)if(a[k]!=null)e.setAttribute(k,a[k]);return e;}
function rich(t,skip,bare){if(t==null)return null;var out=[],buf=null,done=new Set([skip]);String(t).split(/(`[^`]*`|\*\*)/).forEach(function(p){if(!p)return;
  if(p==='**'){if(buf){out.push(h('mark',null,buf));buf=null;}else buf=[];return;}
  var c=p.length>1&&p[0]==='`'&&p[p.length-1]==='`'?p.slice(1,-1):null;(buf||out).push(c!=null?(bare?function(x){return x;}:function(x){return gcode(x,c,done);})(h('code',{class:c.length<=28?'nb':null},c.length<=28?c:brk(c))):bare?p:glink(p,done));});
  if(buf)out.push(buf);return out;} /* **text** is a highlight, `text` is code; code is read first so ** inside it stays literal; the first mention of each glossary term per block is linked */
function pth(p){var out=[];String(p).split('/').forEach(function(x,i){if(i)out.push('/',document.createElement('wbr'));out.push(x);});return out;} /* paths break at slashes */
function brk(t){var out=[];String(t).split(/(?<=[_.,])/).forEach(function(x,i){if(i)out.push(document.createElement('wbr'));out.push(x);});return out;} /* identifiers break after _ . or a comma, not mid-word */
function has(x){return x&&!x.skip;}
function guess(o){return o.inferred&&h('span',{class:'b b-guess'},T.guess);}
function badges(o){return [o.key&&h('span',{class:'b b-key'},T.key),guess(o)];}
function cls(base,o){return base+(o.key?' is-key':'')+(o.inferred?' is-guess':'');}
function ev(o,label){if(o.evidence&&o.evidence.length)return h('details',{class:'evd'},h('summary',null,label||T.showEv+' '+o.evidence.length),h('div',{class:'ev'},o.evidence.map(function(p){return h('code',null,pth(p));})));return o.inferred?h('p',{class:'ev-none'},T.noEv):null;} /* code paths stay folded until asked for */
function points(o){return o&&o.points&&o.points.length?h('ul',{class:'pts'},o.points.map(function(p){return h('li',null,rich(p));})):null;}
function press(list,i){list.forEach(function(b,j){b.setAttribute('aria-pressed',j===i?'true':'false');});}
function table(heads,rows,c){return h('div',{class:'tw'},h('table',{class:c},h('thead',null,h('tr',null,heads.map(function(x){return h('th',null,x);}))),h('tbody',null,rows)));}
var hasRoles=has(D.roles),roleMap={};if(hasRoles)D.roles.roles.forEach(function(r){roleMap[r.id]=r;});
function roleName(id){return roleMap[id]?roleMap[id].label:id;}
var nodeMap={};if(has(D.system))D.system.nodes.forEach(function(n){nodeMap[n.id]=n;});

/* ---------- glossary terms: any prose that names a term (or its aka) opens the meaning in a dialog, so the reader never leaves the section ---------- */
var glBy={},glRe=null,gdlg=h('dialog',{class:'gdlg',onclick:function(e){if(e.target===gdlg)gdlg.close();}});
if(has(D.glossary)){var gw=[];D.glossary.items.forEach(function(g){String(g.term).split(',').concat(g.aka?String(g.aka).split(','):[]).forEach(function(w){w=w.trim();if(w.length>1&&!glBy[w]){glBy[w]=g;gw.push(w);}});});
  gw.sort(function(a,b){return b.length-a.length;}); /* longest first, so 반납 예정일 wins over 반납 */
  /* ASCII words need word edges (loan is not inside loans); Korean takes particles, so it matches inside a word */
  if(gw.length)glRe=new RegExp(gw.map(function(w){return (/^\w/.test(w)?'(?<!\\w)':'')+w.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+(/\w$/.test(w)?'(?!\\w)':'');}).join('|'),'g');}
function gbtn(c,g){return h('span',{class:'gt',role:'button',tabindex:'0',title:T.glossary,onclick:function(e){e.preventDefault();e.stopPropagation();openTerm(g);},onkeydown:function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();openTerm(g);}}},c);} /* a span, since terms also sit inside clickable cards */
function glink(p,done){if(!glRe)return p;var out=[],i=0,m,g;glRe.lastIndex=0;while((m=glRe.exec(p))){g=glBy[m[0]];if(done.has(g))continue;done.add(g);out.push(p.slice(i,m.index),gbtn(m[0],g));i=m.index+m[0].length;}out.push(p.slice(i));return out;}
function gcode(el,c,done){var g=glBy[c];if(!g||done.has(g))return el;done.add(g);return gbtn(el,g);} /* inline code is linked only when it is exactly a term or aka */
function gchips(text){var out=[],done=new Set(),m,g;if(!glRe)return out;text=String(text);glRe.lastIndex=0;while((m=glRe.exec(text))){g=glBy[m[0]];if(!done.has(g)){done.add(g);out.push(gbtn(g.term,g));}}
  if(has(D.glossary))D.glossary.items.forEach(function(g){if(g.where===text&&!done.has(g)){done.add(g);out.push(gbtn(g.term,g));}});return out;} /* terms in a diagram box's label: the box itself is a click target, so they show as chips where its details open */
function openTerm(g){fill(gdlg,h('div',null,h('button',{class:'x',type:'button','aria-label':T.close,onclick:function(){gdlg.close();}},'×'),h('p',{class:'d-sub'},T.glossary),
  h('h3',null,g.term,g.aka&&h('small',null,g.aka)),g.inferred&&h('p',null,h('span',{class:'b b-guess'},T.guess)),h('p',null,rich(g.meaning,g)),g.where&&h('p',null,h('code',null,pth(g.where)))));if(!gdlg.open)gdlg.showModal();}

/* ---------- drawer ---------- */
var drawer=h('aside',{class:'drawer',role:'dialog','aria-hidden':'true'}),scrim=h('div',{class:'scrim',onclick:shut});
function openDrawer(sub,title){drawer.textContent='';var t=h('h3',null,title),c=gchips(t.textContent);add(drawer,[h('button',{class:'x',type:'button','aria-label':T.close,onclick:shut},'×'),sub&&h('p',{class:'d-sub'},sub),t,c.length&&h('p',{class:'d-terms'},T.terms+': ',c),[].slice.call(arguments,2)]);drawer.setAttribute('aria-hidden','false');document.body.classList.add('d-open');drawer.scrollTop=0;}
function shut(){document.body.classList.remove('d-open');drawer.setAttribute('aria-hidden','true');}
document.addEventListener('keydown',function(e){if(e.key!=='Escape'||gdlg.open)return;if(document.body.classList.contains('d-open'))shut();else if(zOpen)unfull();});

/* ---------- full view: the panel's first child is the stage; it is laid out at least window wide, then scaled to fit ---------- */
var zOpen=null;
function big(panel){var z=h('div',{class:'zw'}),b=h('button',{class:'tg fs',type:'button',onclick:function(){zOpen===z?unfull():full(z);}},T.full);z.append(b,panel);z._b=b;return z;}
function fit(){var z=zOpen,st=z&&z._st;if(!st)return;var pad=28,top=56,aw=innerWidth-2*pad,ah=innerHeight-top-pad;
  st.style.cssText=z._css+';position:absolute;margin:0;transform-origin:0 0;transform:none;left:'+pad+'px;top:'+top+'px;width:'+aw+'px';
  var W=Math.max(aw,st.offsetWidth),H;st.style.width=W+'px';H=st.offsetHeight;
  var k=Math.max(.4,Math.min(1,aw/W,ah/H));st.style.transform='scale('+k+')';st.style.left=pad+Math.max(0,(aw-W*k)/2)+'px';st.style.top=top+Math.max(0,(ah-H*k)/2)+'px';}
function full(z){if(zOpen)unfull();zOpen=z;z._st=z.lastChild.firstElementChild;z._css=z._st.style.cssText;z.classList.add('full');document.body.classList.add('z-open');z._b.textContent=T.fullX;fit();}
function unfull(){var z=zOpen;if(!z)return;zOpen=null;z._st.style.cssText=z._css;z.classList.remove('full');document.body.classList.remove('z-open');z._b.textContent=T.full;}
window.addEventListener('resize',function(){if(zOpen)fit();});
/* folding is one choice for the whole page, kept between visits */
function fold(k){var on=!document.body.classList.contains(k);document.body.classList.toggle(k,on);try{localStorage.setItem('atlas.'+k,on?'1':'');}catch(e){}}
function tg(c,k,off,on){return h('button',{class:'tg '+c,type:'button','aria-label':off,onclick:function(){fold(k);}},h('span',{class:'tg-on'},off),h('span',{class:'tg-off'},on));}
function sidePane(list,rest,head){return h('div',{class:'side'},h('div',{class:'side-l'},h('div',{class:'side-top'},tg('side-tg','side-off',T.sideOff,T.sideOn),head),list),h('div',null,rest));}

function lit(w,id){w.svg.classList.toggle('hov',!!id);w.map.forEach(function(v){v.g.classList.toggle('on',!!id&&(v.e.from===id||v.e.to===id));});}
function hoverable(el,w,id){el.addEventListener('mouseenter',function(){lit(w,id);});el.addEventListener('mouseleave',function(){lit(w,null);});el.addEventListener('focusin',function(){lit(w,id);});el.addEventListener('focusout',function(){lit(w,null);});}

/* ---------- picking one group out of many: past MANY the list sits in a sticky column beside the view, so choosing another group needs no scrolling back up ---------- */
var MANY=6;
function sideItem(label,count,c,pick){return h('button',{class:'side-i'+(c?' '+c:''),type:'button',onclick:pick},h('span',null,label),count!=null&&h('i',null,String(count)),h('small',{class:'side-m'}));}
/* a side column headed by kind, then by each item's `group`; btns[i] is the button for items[i] */
function sideGroups(items,kindOf,label,pick){var kinds=[],btns=[],out=[];
  items.forEach(function(x){var k=kindOf(x);if(kinds.indexOf(k)<0)kinds.push(k);});
  kinds.forEach(function(k){var mine=items.filter(function(x){return kindOf(x)===k;}),gs=[];if(k)out.push(h('div',{class:'side-h'},k));
    mine.forEach(function(x){var g=x.group||'';if(gs.indexOf(g)<0)gs.push(g);});
    gs.forEach(function(g){if(g)out.push(h('div',{class:'side-g'},g));
      mine.filter(function(x){return (x.group||'')===g;}).forEach(function(x){var b=sideItem(label(x),null,g?'kid':null,function(){pick(x);});btns[items.indexOf(x)]=b;out.push(b);});});});
  return {el:out,btns:btns};}
function toView(v){if(v.getBoundingClientRect().top<0)v.scrollIntoView({block:'start'});}

function filterBox(rows,text){return h('input',{class:'filter',type:'search',placeholder:T.filter,'aria-label':T.filter,oninput:function(e){var v=e.target.value.toLowerCase();rows.forEach(function(r,i){r.hidden=text[i].indexOf(v)<0;});}});}
