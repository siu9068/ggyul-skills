function secApi(d){
  var access=d.items.some(function(a){return a.access||(a.roles&&a.roles.length);}),n=access?4:3,hd=d.headers||[],sel=null,q,btns=[],ents=[],rows=[],groups=[],tops=[];
  function gOf(a){var group=a.group||(a.path&&a.path[0]==='/'?a.path.replace(/^\/api(?=\/)/,'').replace(/^\/v\d+(?=\/)/,'').split('/')[1]:'')||'';return a.server?(a.server+' '+group).trim():group;}
  function top(g){return g.split(/[\/ ]/)[0];}
  d.items.forEach(function(a){var g=gOf(a);if(groups.indexOf(g)<0)groups.push(g);if(tops.indexOf(top(g))<0)tops.push(top(g));});
  /* groups sharing a first word (tenants/users, tenants/studies) sit together, otherwise in the order the atlas lists them */
  groups=groups.map(function(g,i){return [g,i];}).sort(function(x,y){return tops.indexOf(top(x[0]))-tops.indexOf(top(y[0]))||x[1]-y[1];}).map(function(x){return x[0];});
  groups.forEach(function(g){
    if(g)rows.push({g:g,head:1,tr:h('tr',{class:'grp'},h('td',{colspan:n},g))});
    d.items.forEach(function(a){if(gOf(a)!==g)return;
      var who=a.access||(a.roles&&a.roles.length?a.roles.map(roleName).join(', '):T.unknown);
      rows.push({g:g,text:(g+' '+a.method+' '+a.path+' '+a.desc).toLowerCase(),tr:h('tr',null,h('td',null,h('span',{class:'m '+a.method},a.method)),h('td',null,h('button',{class:'rowbtn',type:'button',onclick:function(){openDrawer((a.server?a.server+' ':'')+a.method,h('code',null,a.path),h('p',null,h('span',{class:'bs'},badges(a))),h('p',null,rich(a.desc)),access&&h('p',null,h('span',{class:'ev-t'},T.who+' '),who),ev(a));}},h('code',null,pth(a.path))),' ',h('span',{class:'bs'},badges(a))),h('td',null,rich(a.desc)),access&&h('td',null,who))});});});
  var named=groups.filter(Boolean),many=named.length>MANY;
  if(named.length>1){
    ents.push({label:T.all,set:null});
    tops.forEach(function(t){var gs=groups.filter(function(g){return g&&top(g)===t;});if(!gs.length)return;
      if(gs.length===1||!many){gs.forEach(function(g){ents.push({label:g,set:[g]});});return;}
      ents.push({label:t,set:gs,c:'par'});gs.forEach(function(g){ents.push({label:g.slice(t.length).replace(/^[\/ ]/,'')||g,set:[g],c:'kid'});});});
    if(groups.indexOf('')>=0)ents.push({label:T.other,set:['']});
    btns=ents.map(function(e,i){var b=many?sideItem(e.label,0,e.c,go):h('button',{class:'tab',type:'button',onclick:go},e.label,h('i'));function go(){press(btns,i);sel=e.set;apply();toView(tbl);}b._e=e;return b;});
    press(btns,0);
  }
  function apply(){var v=q.value.toLowerCase().trim(),hit={},vis={};
    rows.forEach(function(r){if(r.head)return;var ok=r.text.indexOf(v)>=0;if(ok)hit[r.g]=(hit[r.g]||0)+1;r.tr.hidden=!ok||!!sel&&sel.indexOf(r.g)<0;if(!r.tr.hidden)vis[r.g]=1;});
    rows.forEach(function(r){if(r.head)r.tr.hidden=!vis[r.g];});
    btns.forEach(function(b){var e=b._e,k=(e.set||groups).reduce(function(a,g){return a+(hit[g]||0);},0);b.querySelector('i').textContent=String(k);b.classList.toggle('dim',!k);});}
  q=h('input',{class:'filter',type:'search',placeholder:T.filter,'aria-label':T.filter,oninput:apply});
  var tbl=h('div',{class:'panel'},table([hd[0]||T.method,hd[1]||T.path,T.desc].concat(access?[T.who]:[]),rows.map(function(r){return r.tr;}),'mx api')),hint=h('p',{class:'hint'},T.tapApi);
  apply();
  return many?[sidePane([btns],[q,tbl,hint])]:[btns.length?h('div',{class:'tabs'},btns):null,q,tbl,hint];
}
