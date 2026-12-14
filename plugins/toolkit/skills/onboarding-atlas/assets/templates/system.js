/* ---------- system map ---------- */
var srcs=[];if(has(D.system))(D.system.edges||[]).forEach(function(e){if(srcs.indexOf(e.from)<0)srcs.push(e.from);});
function renderMap(nodes,edges,onNode){
  var lanes=D.system.lanes,used=lanes.filter(function(l){return nodes.some(function(n){return n.lane===l;});}),els={};
  /* grid rows of lane names; rows and columns left empty by this set of nodes close up */
  var rows=(D.system.grid||[lanes]).map(function(r){return r.map(function(l){return used.indexOf(l)>=0?l:null;});}).filter(function(r){return r.some(Boolean);}),ci=[],nc=0;
  rows.forEach(function(r){r.forEach(function(l,j){if(l)ci[j]=1;});});ci=ci.map(function(x){return x?++nc:0;});
  var stage=h('div',{class:'map',style:'--n:'+nc});
  rows.forEach(function(r,ri){r.forEach(function(ln,j){if(!ln)return;
    var box=h('div',{class:'lane-n'}),col=h('div',{class:'lane',style:'grid-row:'+(ri+1)+';grid-column:'+ci[j]},h('div',{class:'lane-t'},ln),box);
    nodes.filter(function(n){return n.lane===ln;}).forEach(function(n){
      var b=h('button',{class:cls('node',n),type:'button',onclick:onNode?function(){onNode(n);}:null},h('span',{class:'node-l'},n.label),n.tech&&h('span',{class:'node-s'},n.tech),h('span',{class:'bs'},badges(n)));
      els[n.id]=b;box.append(b);});
    stage.append(col);});});
  var w=wire(stage,edges.map(function(e){var i=srcs.indexOf(e.from);return Object.assign({},e,{c:i<0?null:i%8});}),function(id){return els[id];},Object.keys(els).map(function(k){return els[k];}));
  w.svg.classList.add('tint');if(onNode)Object.keys(els).forEach(function(id){hoverable(els[id],w,id);});
  return{el:stage,els:els,w:w};
}
function nodeDrawer(n){
  var es=D.system.edges||[],lines=[];
  es.forEach(function(e){if(e.from!==n.id&&e.to!==n.id)return;
    lines.push([e.from===n.id?'→ '+nodeMap[e.to].label:'← '+nodeMap[e.from].label,e.label?' : '+e.label:'',' ',guess(e)]);});
  openDrawer(n.lane,n.label,h('p',null,h('span',{class:'bs'},badges(n))),n.tech&&h('p',null,h('code',null,n.tech)),h('p',null,rich(n.desc)),lines.length&&[h('h4',null,T.conn),h('ul',{class:'rel'},lines.map(function(x){return h('li',null,x);}))],ev(n));
}
function secSystem(d){var m=renderMap(d.nodes,d.edges||[],nodeDrawer);return [big(h('div',{class:'panel map-wrap'},m.el)),h('p',{class:'hint'},T.tapNode)];}
