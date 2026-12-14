/* ---------- screens ---------- */
function secScreens(d){
  var kids={},btns=[],lis=new Map(),sel=null,cli=d.frame==='terminal',mock=h('div',{class:'panel mock'+(cli?' cli':'')});
  d.items.forEach(function(x){(kids[x.parent||'']=kids[x.parent||'']||[]).push(x);});
  function pickS(x){sel=x;btns.forEach(function(p){p[1].setAttribute('aria-pressed',p[0]===x?'true':'false');});
    fill(mock,h('div',{class:'mock-bar'},h('code',null,(x.server?x.server+' ':'')+(cli?'$ ':'')+(x.path||x.label))),
      h('div',{class:'mock-body'},(x.blocks&&x.blocks.length?x.blocks:[x.label]).map(function(bk){return h('div',{class:'blk'},bk);})),
      h('div',{class:'mock-desc'},h('h3',null,x.label,' ',h('span',{class:'bs'},badges(x))),h('p',null,rich(x.desc)),hasRoles&&!x.group&&h('p',null,h('span',{class:'ev-t'},T.canSee+' '),h('span',{class:'bs'},(x.roles&&x.roles.length?x.roles.map(roleName):[x.public===true?T.everyone:T.unknown]).map(function(r){return h('span',{class:'b b-role'},r);}))),ev(x)));}
  function ul(p){var list=kids[p];if(!list)return null;return h('ul',{class:'tree'},list.map(function(x){
    var b=h('button',{class:cls('scr',x),type:'button',onclick:function(){pickS(x);}},h('span',{class:'scr-l'},x.server&&x.server+' ',x.label),x.path&&h('code',null,x.path),h('span',{class:'bs'},badges(x)));
    var li=h('li',null,b,ul(x.id));btns.push([x,b]);lis.set(x,li);return li;}));}
  var tree=ul(''),first=d.items.filter(function(x){return x.key;})[0]||d.items[0];pickS(first);
  function sees(x,r){return !r||x.group||x.public===true||(x.roles||[]).indexOf(r)>=0;}
  function keep(r){var shown=[];
    (function walk(list){return (list||[]).map(function(x){var kidsOn=walk(kids[x.id]).some(Boolean),on=sees(x,r)&&!(x.group&&kids[x.id]&&!kidsOn);
      lis.get(x).hidden=!(on||kidsOn);btns.forEach(function(p){if(p[0]===x)p[1].classList.toggle('dim',!on);});if(on)shown.push(x);return on||kidsOn;});})(kids['']);
    if(!shown.length)fill(mock);else if(shown.indexOf(sel)<0||!mock.firstChild)pickS(shown.filter(function(x){return x.key;})[0]||shown[0]);}
  var ids=Object.keys(roleMap).filter(function(r){return d.items.some(function(x){return (x.roles||[]).indexOf(r)>=0;});}),chips=[null].concat(ids).map(function(r,i){return h('button',{class:'tab',type:'button',onclick:function(){press(chips,i);keep(r);}},r?roleName(r):T.all);});
  press(chips,0);
  return [ids.length?h('div',{class:'tabs'},chips):null,h('div',{class:'split'},tree,mock),h('p',{class:'hint'},ids.length?T.tapScreen:T.tapScreen0)];
}
