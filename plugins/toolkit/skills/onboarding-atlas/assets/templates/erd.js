/* ---------- data model: areas, then tables, then columns ---------- */
function secData(d){
  var where={},view=h('div'),rels=d.relations||[];
  d.clusters.forEach(function(c,i){c.tables.forEach(function(t){where[t.name]=i;});});
  var many=d.clusters.length>MANY,cards=d.clusters.map(function(c,i){return many?sideItem(c.label,c.tables.length,null,function(){show(i);toView(view);}):h('button',{class:'cl',type:'button',onclick:function(){show(i);}},h('b',null,c.label),h('span',null,c.tables.length+' '+T.tables),c.tables.map(function(t){return h('code',null,t.name);}));});
  /* the search finds an area by its name or by a table in it, and names the matching tables under the area */
  var find=many&&h('input',{class:'filter',type:'search',placeholder:T.findTable,'aria-label':T.findTable,oninput:function(e){var v=e.target.value.toLowerCase().trim();
    d.clusters.forEach(function(c,i){var hit=v?c.tables.filter(function(t){return (t.name+' '+t.label).toLowerCase().indexOf(v)>=0;}).map(function(t){return t.name;}):[];
      cards[i].hidden=!!v&&!hit.length&&c.label.toLowerCase().indexOf(v)<0;fill(cards[i].lastChild,brk(hit.join('\n')));});}});
  function tableDrawer(t,c){
    var mine=rels.filter(function(r){return r.from===t.name||r.to===t.name;});
    openDrawer(c.label,t.label,h('p',null,h('code',null,t.name),' ',h('span',{class:'bs'},badges(t))),h('p',null,rich(t.desc)),
      table([T.col,T.type,T.meaning],t.columns.map(function(col){return h('tr',null,h('td',null,h('code',null,col.name),' ',col.pk&&h('i',{class:'k'},'PK'),' ',col.fk&&h('i',{class:'k fk'},'FK')),h('td',null,col.type||''),h('td',null,rich(col.desc),' ',col.fk&&h('code',null,'→ '+col.fk),' ',col.inferred&&h('span',{class:'b b-guess'},T.guess),col.evidence&&ev(col)));})),
      t.sample&&[h('h4',null,T.sample),table(Object.keys(t.sample),[h('tr',null,Object.keys(t.sample).map(function(k){var v=t.sample[k];return h('td',null,v===null||v==='null'?h('span',{class:'null'},'NULL'):String(v));}))])],
      mine.length&&[h('h4',null,T.rels),h('ul',{class:'rel'},mine.map(function(r){return h('li',null,h('code',null,r.from),' ',r.kind,' ',h('code',null,r.to),r.label?' : '+r.label:'',' ',r.inferred&&h('span',{class:'b b-guess'},T.guess));}))],
      ev(t));
  }
  function show(i,flash){
    press(cards,i);var c=d.clusters[i],names=c.tables.map(function(t){return t.name;}),els={},stage=h('div',{class:'erd'}),es=[],seen={},ext={};
    c.tables.forEach(function(t){
      var open=function(){tableDrawer(t,c);};
      els[t.name]=h('div',{class:cls('tbl',t)},h('button',{class:'tbl-h',type:'button',onclick:open},h('code',null,t.name),h('span',null,t.label,' ',h('span',{class:'bs'},badges(t)))),
        h('button',{class:'more',type:'button',onclick:open},t.columns.length+T.colsN));
      stage.append(els[t.name]);});
    /* a relation to another area goes to one dashed box per area; its line shows only while a box at either end is hovered, since a hub table has a dozen of them */
    function edge(f,t,r){var k=f+'>'+t;if(seen[k])return;seen[k]=1;es.push({from:f,to:t,label:r.kind==='N:1'?'':r.kind,inferred:r.inferred,far:f[0]==='@'||t[0]==='@'});}
    function far(o){var j=where[o];if(j==null)return null;var x=ext[j]||(ext[j]={j:j,t:[],n:0});if(x.t.indexOf(o)<0)x.t.push(o);x.n++;return '@'+j;}
    rels.forEach(function(r){var a=names.indexOf(r.from)>=0,b=names.indexOf(r.to)>=0,o;
      if(a&&b){if(r.from!==r.to)edge(r.from,r.to,r);}else if(a){if((o=far(r.to)))edge(r.from,o,r);}else if(b){if((o=far(r.from)))edge(o,r.to,r);}});
    Object.keys(ext).map(function(k){return ext[k];}).sort(function(p,q){return q.n-p.n;}).forEach(function(x){
      els['@'+x.j]=h('button',{class:'tbl ghost',type:'button',onclick:function(){show(x.j,x.t[0]);}},h('b',null,'↗ '+d.clusters[x.j].label),h('span',null,brk(x.t.slice(0,3).join(', ')+(x.t.length>3?' +'+(x.t.length-3):''))));
      stage.append(els['@'+x.j]);});
    var src=[];es.forEach(function(e){if(src.indexOf(e.from)<0)src.push(e.from);});
    var w=wire(stage,es.map(function(e){return Object.assign({},e,{c:src.indexOf(e.from)%8});}),function(id){return els[id];},Object.keys(els).map(function(k){return els[k];}));
    w.svg.classList.add('tint');Object.keys(els).forEach(function(id){hoverable(els[id],w,id);});
    fill(view,d.clusters.length>1||!d.lead?h('p',{class:'lead'},rich(c.desc)):null,big(h('div',{class:'panel erd-wrap'},stage)));
    if(flash&&els[flash]){els[flash].classList.add('flash');els[flash].scrollIntoView({block:'center',behavior:calm?'auto':'smooth'});}
  }
  show(Math.min(tab,d.clusters.length-1));var hint=h('p',{class:'hint'},d.clusters.length>1?T.tapTable:T.tapTable1);
  return many?[sidePane(cards,[view,hint],find)]:[d.clusters.length>1?h('div',{class:'clusters'},cards):null,view,hint];
}
