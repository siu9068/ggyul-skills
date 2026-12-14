/* ---------- flowcharts: build.py writes _view, the boxes to draw with _at = [step, lane]: steps run down (TD) or across (LR), each branch keeps its lane ---------- */
function chart(g,sub,open){
  var by={},edges=g._view.edges,td=g.dir==='TD',els={},max=0;
  g.nodes.forEach(function(n){by[n.id]=n;});
  var nodes=g._view.nodes.map(function(v){return Object.assign({},by[v[1]],{id:v[0],_at:[v[2],v[3]]});});
  nodes.forEach(function(n){max=Math.max(max,n._at[0]);});
  var stage=h('div',{class:'sm'+(td?' td':''),style:'--n:'+(max+1)});
  nodes.forEach(function(n){var see=open&&n.see&&open.title(n.see),r=n._at[0]+1,c=n._at[1]+1;
    els[n.id]=h('button',{class:cls('fc '+(n.kind||'step')+(n.tone?' '+n.tone:'')+(see?' see':''),n),type:'button',style:td?'grid-row:'+r+';grid-column:'+c:'grid-column:'+r+';grid-row:'+c,
    onclick:function(){openDrawer(sub,n.label,h('p',null,h('span',{class:'bs'},badges(n))),n.actor&&h('p',null,h('b',null,T.by+': '),n.actor),n.desc&&h('p',null,rich(n.desc)),see&&h('p',null,h('button',{class:'via-c',type:'button',onclick:function(){shut();open.go(n.see);}},T.detail+': '+see)),ev(n));}},h('b',null,n.label),guess(n),n.actor&&h('small',null,n.actor),see&&h('small',{class:'see-m'},T.detail+': '+see));stage.append(els[n.id]);});
  var src=[];edges.forEach(function(e){if(src.indexOf(e.from)<0)src.push(e.from);});
  var w=wire(stage,edges.map(function(e){return{from:e.from,to:e.to,label:e.label,inferred:e.inferred,c:src.indexOf(e.from)%8};}),function(id){return els[id];},nodes.map(function(n){return els[n.id];}));
  w.svg.classList.add('tint');Object.keys(els).forEach(function(id){hoverable(els[id],w,id);});
  return big(h('div',{class:'panel sm-wrap'},stage));
}
/* 업무 플로우: 맨 위 탭은 독립된 흐름과 공통 메커니즘만. 흐름을 고르면 그 흐름에 딸린 차트(예외 경로, 먼저 거치는 단계, 안에서 쓰는 단계)가
   아래 줄에 모이고, 고른 차트는 같은 자리에서 바뀐다. 메커니즘 차트는 자기를 쓰는 흐름을 보여 준다. */
function secProcess(d){
  var items=d.items,ids=items.map(function(x){return x.id;}),mech=((D.coverage||{}).found||{}).mechanisms||[];
  var gate=hasRoles&&D.roles.gate?D.roles.gate:null,view=h('div'),root,cur;
  function get(id){var j=ids.indexOf(id);return j>=0?items[j]:(id==='gate'?gate:null);}
  function name(id){var g=get(id);return g?(id==='gate'?T.gate:g.title):null;}
  function top(id){var g=get(id),k=0;while(g&&g.parent&&get(g.parent)&&k++<9){id=g.parent;g=get(id);}return id;}
  function kids(id){return items.filter(function(x){return x.parent===id;}).map(function(x){return x.id;});}
  function sees(g){return (g.nodes||[]).map(function(n){return n.see;}).filter(function(x){return x&&get(x);});}
  function uniq(a){return a.filter(function(x,i){return x&&get(x)&&a.indexOf(x)===i;});}
  /* 이 흐름 가족의 모든 차트: 자기와 자식, 그리고 그들이 via, uses, see로 가리키는 차트 */
  function family(r){var own=[r].concat(kids(r)),before=[],inside=[];
    own.forEach(function(id){var g=get(id);before=before.concat(g.via||[]);inside=inside.concat(g.uses||[],sees(g));});
    before=uniq(before).filter(function(x){return own.indexOf(x)<0;});inside=uniq(inside).filter(function(x){return own.indexOf(x)<0&&before.indexOf(x)<0;});
    return {own:own,before:before,inside:inside};}
  function usedBy(id){return items.filter(function(x){return x.id!==id&&!x.parent&&((x.via||[]).concat(x.uses||[],sees(x)).indexOf(id)>=0||kids(x.id).some(function(k){var g=get(k);return (g.via||[]).concat(g.uses||[],sees(g)).indexOf(id)>=0;}));}).map(function(x){return x.id;});}
  function kindOf(x){return mech.indexOf(x.id)>=0?T.mechG:T.flowG;}
  var tops=items.filter(function(x){return !x.parent||!get(x.parent);}),groups=[],many=tops.length>MANY;
  tops=tops.filter(function(x){return kindOf(x)===T.flowG;}).concat(tops.filter(function(x){return kindOf(x)===T.mechG;}));
  tops.forEach(function(x){var g=x.group||(mech.indexOf(x.id)>=0?T.mechG:T.flowG);if(groups.indexOf(g)<0)groups.push(g);});
  groups.sort(function(a,b){return (a===T.mechG)-(b===T.mechG);});
  var topBtns={},col=many&&sideGroups(tops,kindOf,function(x){return rich(x.title,null,1);},function(x){go(x.id,x.id);toView(view);});
  if(col)tops.forEach(function(x,i){topBtns[x.id]=col.btns[i];});
  var head=!many&&h('div',{class:'pgroups'},groups.map(function(g){return h('div',{class:'pgroup'},h('span',{class:'pg-t'},g),h('div',{class:'tabs'},tops.filter(function(x){return (x.group||(mech.indexOf(x.id)>=0?T.mechG:T.flowG))===g;}).map(function(x){
    return topBtns[x.id]=h('button',{class:'tab',type:'button',onclick:function(){go(x.id,x.id);}},x.title);})));}));
  var opener={title:name,go:function(id){go(root,id);}};
  function refusals(id,f){
    if((f.via||[]).indexOf(id)<0)return '';
    return (get(id).nodes||[]).filter(function(n){return n.kind==='end'&&n.tone==='no'&&(f.exits||[]).some(function(x){return n.label.indexOf(x.result)>=0;});}).map(function(n){return n.label;}).join(', ');}
  function chip(id,label,codes){return h('button',{class:'tab tab-s',type:'button','aria-pressed':id===cur?'true':'false',onclick:function(){go(root,id);}},label||name(id),codes&&h('i',{class:'codes'},codes));}
  function go(r,id){
    root=top(r);cur=id;var fam=family(root),f=get(cur),inFam=fam.own.concat(fam.before,fam.inside).indexOf(cur)>=0;
    if(!inFam){root=top(cur);fam=family(root);}
    Object.keys(topBtns).forEach(function(k){topBtns[k].setAttribute('aria-pressed',k===root?'true':'false');});
    var users=mech.indexOf(root)>=0?usedBy(root):[];
    var bar=(fam.own.length+fam.before.length+fam.inside.length+users.length>1)&&h('div',{class:'fam'},
      fam.own.length>1&&h('div',{class:'fam-r own'},h('span',{class:'pg-t'},T.thisFlow),h('div',{class:'fam-c'},fam.own.map(function(id,i){return chip(id,i?name(id):T.mainPath);}))),
      fam.before.length&&h('div',{class:'fam-r'},h('span',{class:'pg-t'},T.beforeG),h('div',{class:'fam-c'},fam.before.map(function(id){return chip(id,null,refusals(id,f));}))),
      fam.inside.length&&h('div',{class:'fam-r'},h('span',{class:'pg-t'},T.insideG),h('div',{class:'fam-c'},fam.inside.map(function(id){return chip(id);}))),
      users.length&&h('div',{class:'fam-r'},h('span',{class:'pg-t'},T.usedBy),h('div',{class:'fam-c'},users.map(function(u){return h('button',{class:'tab tab-s',type:'button',onclick:function(){go(u,u);}},name(u));}))));
    var crumb=cur!==root&&h('p',{class:'crumb'},h('button',{class:'linkish',type:'button',onclick:function(){go(root,root);}},name(root)),' / ',h('b',null,name(cur)));
    fill(view,bar,crumb,guess(f),points(f),f.example&&h('p',{class:'ex'},T.example+': ',rich(f.example)),via(f,!!bar),chart(f,f.title,opener),ev(f));
  }
  /* 차트 첫 상자보다 먼저 도는 공통 단계: 진입점과, 거치는 차트마다 그 차트의 거절 결과 */
  function via(f,inBar){
    if(!f.entry&&!(f.via&&f.via.length))return null;
    return h('div',{class:'via'},f.entry&&h('span',{class:'via-in'},T.entry+' ',/`/.test(f.entry.at)?rich(f.entry.at):h('code',null,f.entry.at)),
      (inBar&&cur===root?[]:f.via||[]).map(function(id){var g=get(id);if(!g)return null;
        var outs=refusals(id,f);
        return h('button',{class:'via-c',type:'button',onclick:function(){go(root,id);}},T.before+' '+name(id),outs.length?h('i',null,outs):null);}));
  }
  var start=items[Math.min(tab,items.length-1)];go(start.id,start.id);var hint=h('p',{class:'hint'},T.tapChart);
  return many?[sidePane([col.el],[view,hint])]:[items.length>1?head:null,view,hint];
}
