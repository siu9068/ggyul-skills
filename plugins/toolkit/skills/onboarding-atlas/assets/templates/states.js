/* ---------- state machines you can walk through ---------- */
function secStates(d){
  var view=h('div'),many=d.items.length>MANY,lab=function(mc){return rich(mc.title||mc.entity,null,1);},col=many&&sideGroups(d.items,function(){return '';},lab,function(mc){show(d.items.indexOf(mc));toView(view);});
  var tabs=many?col.btns:d.items.map(function(mc,i){return h('button',{class:'tab',type:'button',onclick:function(){show(i);}},lab(mc));});
  function show(i){press(tabs,i);fill(view,machine(d.items[i]));}
  show(Math.min(tab,d.items.length-1));var hint=h('p',{class:'hint'},T.tapState);
  return many?[sidePane([col.el],[view,hint])]:[d.items.length>1?h('div',{class:'tabs'},tabs):null,view,hint];
}
function machine(mc){
  var els={},byId={},pairs={},edges=[],cur,sim=h('div',{class:'panel sim','aria-live':'polite'});
  /* build.py places every state (_at = [distance from the initial state, row]) */
  var cols=0;mc.states.forEach(function(st){byId[st.id]=st;cols=Math.max(cols,st._at[0]+1);});
  var stage=h('div',{class:'sm',style:'--n:'+cols});
  mc.states.forEach(function(st){els[st.id]=h('button',{class:'st'+(st.terminal?' end':'')+(st.id===mc.initial?' start':''),type:'button',style:'grid-column:'+(st._at[0]+1)+';grid-row:'+(st._at[1]+1),onclick:function(){set(st.id);}},h('b',null,st.label),h('code',null,brk(st.id)));stage.append(els[st.id]);});
  mc.transitions.forEach(function(t){if(t.from===t.to)return;var k=t.from+'>'+t.to;
    if(!pairs[k]){pairs[k]={from:t.from,to:t.to,labels:[]};edges.push(pairs[k]);}
    pairs[k].labels.push(t);});
  edges.forEach(function(e){e.inferred=e.labels.every(function(t){return t.inferred;});
    e.label=e.labels.map(function(t){return (t.inferred&&!e.inferred?T.guess+' ':'')+t.trigger;}).join(' / ');});
  var w=wire(stage,edges,function(id){return els[id];},Object.keys(els).map(function(k){return els[k];}));w.svg.classList.add('has-on');
  function set(id){
    cur=id;var st=byId[id],out=mc.transitions.filter(function(t){return t.from===id;});
    Object.keys(els).forEach(function(k){els[k].classList.toggle('cur',k===id);});
    w.map.forEach(function(v){v.g.classList.toggle('on',v.e.from===id);});
    fill(sim,h('p',{class:'sim-now'},T.now+': ',h('b',null,st.label),' ',h('code',null,st.id),' ',gchips(st.label+' '+st.id)),h('p',null,rich(st.desc)),
      out.length?[h('h4',{class:'sub',style:'margin-top:14px'},T.canHappen),h('div',{class:'moves'},out.map(function(t){return h('button',{class:cls('move',t),type:'button',onclick:function(){set(t.to);}},h('b',null,t.trigger,' → ',byId[t.to].label),h('span',null,t.actor?T.by+': '+t.actor+' ':'',h('span',{class:'bs'},badges(t))),t.note&&h('span',{style:'display:block'},rich(t.note)),ev(t));}))]:h('p',null,h('b',null,T.terminal)),
      id!==mc.initial&&h('div',{class:'ctl'},h('button',{class:'btn',type:'button',onclick:function(){set(mc.initial);}},'↺ '+T.reset)));
  }
  set(mc.initial);
  return [big(h('div',{class:'panel sm-wrap'},stage)),sim];
}
