/* ---------- flows: every flow as a sequence diagram, the animated map folded under it ---------- */
function who(id){return nodeMap[id]?nodeMap[id].label:roleName(id);}
function secFlows(d){
  return d.items.map(function(f,i){
    var more=h('details',{class:'evd play'},h('summary',null,T.playMap));
    more.addEventListener('toggle',function(){if(more.open&&!more._b){more._b=1;add(more,flowView(f));}}); /* built on open: the map needs a visible box to draw its lines */
    function pick(st,j){
      openDrawer(f.title,(j+1)+'. '+st.label,h('p',null,h('span',{class:'bs'},badges(st))),h('p',null,rich(st.detail)),
        st.payload&&h('details',{class:'evd'},h('summary',null,T.payload),h('pre',null,typeof st.payload==='string'?st.payload:JSON.stringify(st.payload,null,2))),ev(st));
    }
    return h('div',{class:'flow'},h('h3',null,/^\d+\.\s/.test(f.title)?f.title:(i+1)+'. '+f.title,' ',guess(f)),f.example&&h('p',{class:'ex'},T.example+': ',rich(f.example)),
      big(h('div',{class:'panel seq-wrap'},seqView(f,pick))),
      table([T.step,T.sender,T.receiver,T.effect,T.evidence],f.steps.map(function(st,j){
        var paths=st.evidence||[],file=paths.length?paths[0].split(':')[0].split('/').pop():'';
        if(paths.length>1)file+=' +'+(paths.length-1);
        return h('tr',null,
          h('td',null,h('button',{class:'rowbtn',type:'button',onclick:function(){pick(st,j);}},(j+1)+'. '+st.label),' ',guess(st)),
          h('td',{'data-label':T.sender},who(st.from)),h('td',{'data-label':T.receiver},who(st.to)),
          h('td',null,rich(st.detail)),h('td',null,ev(st,file)));
      }),'flow-steps'),more);
  });
}
function flowView(f){
  var ids=[],seen={},edges=[];
  f.steps.forEach(function(st){[st.from,st.to].forEach(function(x){if(nodeMap[x]&&ids.indexOf(x)<0)ids.push(x);});var k=st.from+'>'+st.to;if(st.from!==st.to&&nodeMap[st.from]&&nodeMap[st.to]&&!seen[k]){seen[k]=1;edges.push({from:st.from,to:st.to});}});
  var m=renderMap(D.system.nodes.filter(function(n){return ids.indexOf(n.id)>=0;}),edges,null),pkt=s('circle',{class:'pkt',r:7});
  m.w.svg.append(pkt);m.w.svg.classList.add('has-on');
  var cur=0,timer=null,raf=0,cap=h('div',{class:'panel cap','aria-live':'polite'});
  var bPrev=h('button',{class:'btn',type:'button',onclick:function(){halt();go(cur-1);}},'◀ '+T.prev),bNext=h('button',{class:'btn pri',type:'button',onclick:function(){halt();go(cur+1);}},T.next+' ▶'),bPlay=h('button',{class:'btn',type:'button',onclick:function(){timer?halt():play();}},'⏵ '+T.play);
  function halt(){clearInterval(timer);timer=null;bPlay.textContent='⏵ '+T.play;}
  function play(){if(cur>=f.steps.length-1)go(0);bPlay.textContent='⏸ '+T.stop;timer=setInterval(function(){if(cur>=f.steps.length-1)halt();else go(cur+1);},2600);}
  function go(i){
    cur=Math.max(0,Math.min(f.steps.length-1,i));var st=f.steps[cur],k=st.from+'>'+st.to;
    Object.keys(m.els).forEach(function(id){var on=id===st.from||id===st.to;m.els[id].classList.toggle('on',on);m.els[id].classList.toggle('dim',!on);m.els[id].classList.toggle('pulse',on&&st.from===st.to);});
    m.w.map.forEach(function(v,key){v.g.classList.toggle('on',key===k);});
    fill(cap,h('div',{class:'cap-n'},String(cur+1),h('small',null,' / '+f.steps.length)),h('h3',null,who(st.from)+' : '+st.label,' ',h('span',{class:'bs'},badges(st))),h('p',null,rich(st.detail)),h('div',{style:'grid-column:2'},st.payload&&h('details',{class:'evd'},h('summary',null,T.payload),h('pre',null,typeof st.payload==='string'?st.payload:JSON.stringify(st.payload,null,2))),ev(st)));
    bPrev.disabled=cur===0;bNext.disabled=cur===f.steps.length-1;fly(m.w.map.get(k));
  }
  function fly(v){
    cancelAnimationFrame(raf);if(!v||calm||only){pkt.style.display='none';return;}
    pkt.style.display='none';var t0=performance.now(); /* a hidden view has no line yet: show the dot once there is one */
    (function tick(ts){if(!pkt.isConnected)return;var L=v.p.getTotalLength();if(L){pkt.style.display='';var u=Math.min(1,((ts-t0)%1700)/1150),p=v.p.getPointAtLength(L*(u<.5?2*u*u:1-Math.pow(-2*u+2,2)/2));pkt.setAttribute('cx',p.x);pkt.setAttribute('cy',p.y);}raf=requestAnimationFrame(tick);})(t0);
  }
  go(0);
  return [big(h('div',{class:'panel map-wrap'},m.el)),cap,h('div',{class:'ctl'},bPrev,bNext,bPlay)];
}
function seqView(f,pick){
  var order=[];f.steps.forEach(function(st){[st.from,st.to].forEach(function(x){if(order.indexOf(x)<0)order.push(x);});});
  var n=order.length,body=h('div',{class:'seq-b'},order.map(function(id,i){return h('i',{class:'life',style:'left:'+((i+.5)/n*100)+'%'});}));
  f.steps.forEach(function(st,i){
    var a=order.indexOf(st.from),b=order.indexOf(st.to),lo=Math.min(a,b),w=Math.abs(a-b),txt=h('span',null,(i+1)+'. ',st.inferred&&[guess(st),' '],st.label);
    var gs=(st.inferred?' guess':'')+(st.reply?' reply':''),arr=w?h('div',{class:'arr '+(b>a?'r':'l')+gs,style:'left:'+((lo+.5)/n*100)+'%;width:'+(w/n*100)+'%;--i:'+i},txt):h('div',{class:'arr self'+gs,style:'left:'+((a+.5)/n*100)+'%'},txt);
    body.append(h('button',{class:'seq-r',type:'button',onclick:function(){pick(st,i);}},arr));});
  return h('div',{class:'seq',style:'--n:'+n},h('div',{class:'seq-h'},order.map(function(id){return h('div',{class:'seq-p'},who(id));})),body);
}
