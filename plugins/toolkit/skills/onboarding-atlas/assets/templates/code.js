function secCodemap(d){
  var kids={};
  function base(f){return f.path.replace(/\/$/,'');}
  function par(f){var best=null;d.tree.forEach(function(g){if(g!==f&&f.path.indexOf(base(g)+'/')===0&&(!best||g.path.length>best.path.length))best=g;});return best;}
  d.tree.forEach(function(f){var p=par(f),k=p?p.path:'';(kids[k]=kids[k]||[]).push(f);});
  function item(f,pre){return h('li',null,h('div',{class:cls('file',f)},h('div',null,h('code',null,pth(base(f).slice(pre.length))),' ',h('span',{class:'bs'},badges(f))),h('div',null,rich(f.role))),ul(f.path,base(f)+'/'));}
  function ul(k,pre){return kids[k]&&h('ul',{class:'tree ftree'},kids[k].map(function(f){return item(f,pre);}));}
  /* top-level entries that share a folder hang under that folder, so the folder is written once */
  var roots=kids['']||[],cnt={},done={};
  roots.forEach(function(f){var b=base(f);for(var i=b.indexOf('/');i>0;i=b.indexOf('/',i+1))cnt[b.slice(0,i+1)]=(cnt[b.slice(0,i+1)]||0)+1;});
  function dir(f){var b=base(f),best='';Object.keys(cnt).forEach(function(k){if(cnt[k]>1&&b.indexOf(k)===0&&k.length>best.length)best=k;});return best;}
  var top=h('ul',{class:'tree ftree'},roots.map(function(f){var dr=dir(f);if(!dr)return item(f,'');if(done[dr])return null;done[dr]=1;
    return h('li',null,h('div',{class:'file dir'},h('code',null,pth(dr))),h('ul',{class:'tree ftree'},roots.filter(function(g){return dir(g)===dr;}).map(function(g){return item(g,dr);})));}));
  return [h('h3',{class:'sub'},T.folders),top,
    d.tasks&&d.tasks.length&&[h('h3',{class:'sub'},T.tasks),d.tasks.map(function(t){return h('details',{class:'task'},h('summary',null,rich(t.want)),h('div',null,h('p',null,rich(t.how)),h('div',{class:'ev'},h('span',{class:'ev-t'},T.open),(t.open||[]).map(function(p){return h('code',null,pth(p));}))));})]];
}
function secRunbook(d){
  return [d.local&&d.local.length&&[h('h3',{class:'sub'},T.local),h('div',{class:'term'},d.local.map(function(c,i){var b=h('button',{type:'button',onclick:function(){(navigator.clipboard?navigator.clipboard.writeText(c.cmd):Promise.reject()).then(function(){b.textContent=T.copied;},function(){});}},T.copy);return h('div',{class:'term-r'},h('i',null,String(i+1)),h('code',null,c.cmd),b,h('p',null,rich(c.desc),h('span',{class:'b '+(c.status==='ran'?'ok':c.status==='failed'?'bad':'unv')},c.status==='ran'?'✓ '+T.ran:c.status==='failed'?'✕ '+T.failed:T.unverified),c.note&&h('details',{class:'evd'},h('summary',null,T.outcome),h('div',null,rich(c.note)))));}))],
    d.env&&d.env.length&&[h('h3',{class:'sub'},T.env),h('div',{class:'panel'},table([T.name,T.desc],d.env.map(function(e){return h('tr',null,h('td',null,h('code',null,e.name),' ',e.required&&h('span',{class:'b b-key'},e.required===true?T.required:e.required),' ',e.inferred&&h('span',{class:'b b-guess'},T.guess)),h('td',null,rich(e.desc)));})))],
    d.deploy&&d.deploy.length&&[h('h3',{class:'sub'},T.deploy),h('div',{class:'pipe'},d.deploy.map(function(st){return h('div',{class:cls('stage',st)},h('b',null,st.stage,' ',guess(st)),h('span',null,rich(st.desc)),ev(st));}))]];
}
