/* ---------- roles ---------- */
/* drawn, not typed: font glyphs for ✓ ✕ △ come out thin and at different sizes */
function mark(v){if(v==null||v==='')return h('span',{class:'mk',title:T.unknown,role:'img','aria-label':T.unknown},'?');var k=v===true?['y',T.yes,'M3.5 8.5l3 3 6-7']:typeof v==='string'?['cnd',v,'M8 3.2L13.2 12.4H2.8Z']:['nope',T.no,'M4.5 4.5l7 7M11.5 4.5l-7 7'],i=s('svg',{viewBox:'0 0 16 16',width:15,height:15,'aria-hidden':'true'});i.append(s('path',{d:k[2]}));return h('span',{class:'mk '+k[0],title:k[1],role:'img','aria-label':k[1]},i);}
function secRoles(d){
  var cards=d.roles.map(function(r,i){return h('button',{class:'rolecard',type:'button',onclick:function(){press(cards,i);tb.querySelectorAll('.c').forEach(function(c){c.classList.toggle('hl',c.dataset.r===r.id);});}},h('b',null,r.label,' ',h('code',null,r.id)),h('span',null,rich(r.desc)));});
  var rows=[],grp=null,unknown=false;
  d.actions.forEach(function(a){
    if(a.group&&a.group!==grp){grp=a.group;rows.push(h('tr',{class:'grp'},h('td',{colspan:d.roles.length+1},grp)));}
    rows.push(h('tr',null,h('td',null,h('button',{class:'rowbtn',type:'button',onclick:function(){openDrawer(a.group||T.action,a.label,guess(a),h('ul',{class:'rel'},d.roles.map(function(r){var v=(a.allow||{})[r.id];return h('li',null,mark(v),h('b',null,r.label),typeof v==='string'?' : '+v:'');})),a.note&&h('p',null,rich(a.note)),ev(a));}},a.label),' ',h('span',{class:'bs'},badges(a))),d.roles.map(function(r){var v=(a.allow||{})[r.id];
      if(v==null||v==='')unknown=true;return h('td',{class:'c','data-r':r.id},mark(v));})));});
  var tb=table([T.action].concat(d.roles.map(function(r){return r.label;})),rows,'mx rm');
  tb.querySelectorAll('th').forEach(function(th,i){if(i){th.className='c';th.dataset.r=d.roles[i-1].id;}});
  var gate=d.gate&&[h('h3',{class:'sub',style:'margin-top:0'},d.gate.title||T.gate,' ',guess(d.gate)),points(d.gate),chart(d.gate,d.gate.title||T.gate),ev(d.gate),h('h3',{class:'sub'},T.action)];
  return [gate,h('div',{class:'rolecards'},cards),h('p',{class:'mx-lg'},h('span',null,mark(true),' '+T.yes),h('span',null,mark('…'),' '+T.cond),h('span',null,mark(false),' '+T.no),unknown&&h('span',null,mark(null),' '+T.unknown)),h('div',{class:'panel'},tb),h('p',{class:'hint'},T.tapRole+' '+T.tapAction)];
}
