function secTakeaways(list){return [h('div',{class:'takes'},list.map(function(t,i){return h('button',{class:cls('panel take',t),type:'button',onclick:function(){openDrawer(T.remember+' '+(i+1),rich(t.title),t.inferred&&h('p',null,h('span',{class:'b b-guess'},T.guess)),h('p',null,rich(t.body)),ev(t),t.section&&h('p',null,h('a',{href:'#'+t.section},title(t.section)+' →')));}},h('b',null,rich(t.title),' ',t.inferred&&h('span',{class:'b b-guess'},T.guess)),t.section&&h('i',null,title(t.section)));})),h('p',{class:'hint'},T.tapCard)];}
function secPurpose(d){
  return [h('p',{class:'problem'},rich(d.problem)),
    d.users&&d.users.length&&h('figure',{class:'participants'},
      h('figcaption',null,D.meta.project),
      h('div',{class:'users','aria-label':T.users,role:'group'},d.users.map(function(u){
        return h('div',{class:cls('panel user',u)},h('b',null,u.name,' ',guess(u)),h('p',null,rich(u.goal)));
      }))),
    d.story&&d.story.length&&[h('h3',{class:'sub'},T.story),h('ol',{class:'story'},d.story.map(function(p,i){
      return h('li',{class:cls('sp',p)},h('span',{class:'n','aria-hidden':'true'},String(i+1)),
        h('b',null,p.who,' ',guess(p)),h('p',null,rich(p.does)),p.result&&h('p',{class:'res'},rich(p.result)));
    }))]];
}

function secPitfalls(d){return [h('div',{class:'pit'},d.items.map(function(x){return h('button',{class:cls('panel pit-c',x),type:'button',onclick:function(){openDrawer(!x.evidence||!x.evidence.length?T.unknown:x.checked==='reproduced'?T.repro:x.checked==='read'?T.readOnly:T.unknown,rich(x.title),h('p',null,h('span',{class:'bs'},badges(x))),h('p',null,rich(x.what)),x.impact&&h('p',null,h('b',null,T.impact+': '),rich(x.impact)),ev(x));}},h('b',null,rich(x.title),' ',h('span',{class:'bs'},badges(x))),x.impact&&h('p',{class:'imp'},rich(x.impact)));})),h('p',{class:'hint'},T.tapCard)];}

function secGlossary(d){
  var cards=d.items.map(function(g){return h('div',{class:cls('panel term-c',g)},h('b',null,g.term),g.aka&&h('small',null,g.aka),' ',g.inferred&&h('span',{class:'b b-guess'},T.guess),h('p',null,rich(g.meaning,g)),g.where&&h('code',null,g.where));});
  return [filterBox(cards,d.items.map(function(g){return (g.term+' '+(g.aka||'')+' '+g.meaning).toLowerCase();})),h('div',{class:'gl'},cards)];
}

function secUnknowns(list){
  var skips=ORDER.filter(function(id){return D[id]&&D[id].skip;}),om=(D.coverage||{}).omitted||[];
  return [h('ul',{class:'unk'},(list||[]).map(function(u){return h('li',null,h('b',null,rich(u.q)),u.why&&h('span',null,rich(u.why)),u.ask&&h('div',null,h('span',{class:'ask'},T.ask+': '+u.ask)));})),
    (D.coverage||{}).how&&h('details',{class:'task'},h('summary',null,T.how),h('div',null,rich(D.coverage.how))),
    (D.coverage||{}).audit&&(function(a){return h('details',{class:'task'},h('summary',null,T.audit),h('div',null,a.checked&&h('p',null,rich(a.by+': '+a.checked)),a.fixed&&h('p',null,rich(a.fixed)),a.rounds&&a.rounds.length&&h('ul',null,a.rounds.map(function(r){var f=r.findings||{},v=r.severity||{};return h('li',null,r.round+T.roundN+' '+r.by+': '+T.unitsN+' '+r.units+', WRONG '+(f.WRONG||0)+', PARTIAL '+(f.PARTIAL||0)+', MISSING '+(f.MISSING||0)+', BAD_EVIDENCE '+(f.BAD_EVIDENCE||0)+', high '+(v.high||0)+', medium '+(v.medium||0)+', low '+(v.low||0)+', '+T.blockN+' '+(r.blocking||0)+', '+T.rejN+' '+(r.rejected||0)+', '+T.passN+' '+(r.passed||0));})),a.sample&&a.sample.length&&h('ul',null,a.sample.map(function(o){return h('li',null,rich(T.spot+': '+o));})),a.open&&a.open.length&&h('ul',null,a.open.map(function(o){return h('li',null,rich(o));}))));})(D.coverage.audit),
    om.length&&[h('h3',{class:'sub'},T.omitted),h('ul',{class:'unk'},om.map(function(o){return h('li',null,h('b',null,rich(o.what)),h('span',null,rich(o.why)));}))],
    skips.length&&[h('h3',{class:'sub'},T.na),h('ul',{class:'unk'},skips.map(function(id){return h('li',null,h('b',null,title(id)),h('span',null,D[id].skip));}))]];
}
