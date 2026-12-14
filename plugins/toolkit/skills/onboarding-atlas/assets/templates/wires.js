/* ---------- measured edges: boxes are laid out by CSS, lines are routed around every box that is not an end ---------- */
function wire(stage,edges,el,all){
  var svg=s('svg',{class:'wires','aria-hidden':'true'}),map=new Map(),G=24;stage.prepend(svg);stage._pad=0;
  var labels=s('g',{});
  /* labels sit in one layer above every line, so no later line is drawn over an earlier label; g switches a line and its label together */
  edges.forEach(function(e){var at={class:'edge'+(e.inferred?' guess':'')+(e.far?' far':''),style:e.c!=null?'color:var(--e'+e.c+')':null},G1=s('g',at),L1=s('g',at),p=s('path',{class:'ep'}),a=s('path',{class:'ea',d:'M0 0L-9 -4.5L-9 4.5Z'}),t=s('text',{class:'et'});t.textContent=(e.inferred?T.guess+' ':'')+(e.label||'');G1.append(p,a);L1.append(t);svg.append(G1);labels.append(L1);
    var g={classList:{toggle:function(c,on){G1.classList.toggle(c,on);L1.classList.toggle(c,on);}},style:{set display(x){G1.style.display=x;L1.style.display=x;}}};
    map.set(e.from+'>'+e.to,{g:g,p:p,a:a,t:t,e:e});});
  svg.append(labels);
  function box(n,R){var r=n.getBoundingClientRect(),k=R.k,l=(r.left-R.left)/k,t=(r.top-R.top)/k,w=r.width/k,hh=r.height/k;return{l:l,r:l+w,t:t,b:t+hh,w:w,h:hh,cx:l+w/2,cy:t+hh/2};}
  function hit(p,q){return p.l<q.r&&p.r>q.l&&p.t<q.b&&p.b>q.t;}
  function free(pts,boxes,a,b,gap=5){for(var i=0;i<pts.length-1;i++){var q={l:Math.min(pts[i][0],pts[i+1][0])-gap,r:Math.max(pts[i][0],pts[i+1][0])+gap,t:Math.min(pts[i][1],pts[i+1][1])-gap,b:Math.max(pts[i][1],pts[i+1][1])+gap};
    if(boxes.some(function(o){return o!==a&&o!==b&&hit(q,o);}))return false;}return true;}
  function plan(a,b,boxes,floor,top,W){
    var dx=b.cx-a.cx,dy=b.cy-a.cy,hg=dx>0?b.l-a.r:a.l-b.r,vg=dy>0?b.t-a.b:a.t-b.b,sx=dx>0?1:-1;
    if(hg>10){
      var xa=sx>0?a.r:a.l,xb=sx>0?b.l:b.r,sa=sx>0?'r':'l',sb=sx>0?'l':'r',mid=(a.cy+b.cy)/2;
      if(free([[xa+sx*7,Math.min(a.cy,b.cy)-2],[xb-sx*7,Math.max(a.cy,b.cy)+2]],boxes,a,b))return{k:'h',sa:sa,sb:sb};
      var x1=xa+sx*G,x2=xb-sx*G,i,ys=[floor];
      /* Reserve space for the later port offsets on busy nodes. */
      for(i=0;i<2;i++){var mx=i?x2:x1;if(free([[xa,a.cy],[mx,a.cy],[mx,b.cy],[xb,b.cy]],boxes,a,b,13))return{k:'z',sa:sa,sb:sb,mx:mx};}
      boxes.forEach(function(o){ys.push(o.t-16,o.b+16);});
      ys=ys.filter(function(y){return y>top&&y<=floor;}).sort(function(p,q){return Math.abs(p-mid)-Math.abs(q-mid);});
      for(i=0;i<ys.length;i++)if(free([[xa,a.cy],[x1,a.cy],[x1,ys[i]],[x2,ys[i]],[x2,b.cy],[xb,b.cy]],boxes,a,b))return{k:'u',sa:sa,sb:sb,x1:x1,x2:x2,y:ys[i]};
      return{k:'u',sa:sa,sb:sb,x1:x1,x2:x2,y:floor};
    }
    if(vg>10){
      var down=dy>0,ya=down?a.b:a.t,yb=down?b.t:b.b;
      if(free([[Math.min(a.cx,b.cx)-2,ya+(down?7:-7)],[Math.max(a.cx,b.cx)+2,yb-(down?7:-7)]],boxes,a,b))return{k:'v',sa:down?'b':'t',sb:down?'t':'b'};
      var xr=Math.max(a.r,b.r)+G,xl=Math.min(a.l,b.l)-G;
      if(xl>4&&(xr>W-4||!free([[a.r,a.cy],[xr,a.cy],[xr,b.cy],[b.r,b.cy]],boxes,a,b))&&free([[a.l,a.cy],[xl,a.cy],[xl,b.cy],[b.l,b.cy]],boxes,a,b))return{k:'z',sa:'l',sb:'l',mx:xl};
      return{k:'z',sa:'r',sb:'r',mx:xr};
    }
    return{k:'line',sa:'r',sb:'l'};
  }
  function port(o,side,off){return side==='r'?[o.r,o.cy+off]:side==='l'?[o.l,o.cy+off]:side==='b'?[o.cx+off,o.b]:[o.cx+off,o.t];}
  function poly(pts){var d='M'+pts[0][0]+' '+pts[0][1];
    for(var i=1;i<pts.length-1;i++){var p=pts[i-1],c=pts[i],n=pts[i+1],r=Math.min(9,(Math.abs(p[0]-c[0])+Math.abs(p[1]-c[1]))/2,(Math.abs(n[0]-c[0])+Math.abs(n[1]-c[1]))/2);
      d+='L'+(c[0]+Math.sign(p[0]-c[0])*r)+' '+(c[1]+Math.sign(p[1]-c[1])*r)+'Q'+c[0]+' '+c[1]+','+(c[0]+Math.sign(n[0]-c[0])*r)+' '+(c[1]+Math.sign(n[1]-c[1])*r);}
    return d+'L'+pts[pts.length-1][0]+' '+pts[pts.length-1][1];}
  function draw(){
    var B=stage.getBoundingClientRect();if(!B.width||!stage.offsetWidth)return;var R={left:B.left,top:B.top,k:B.width/stage.offsetWidth,width:stage.offsetWidth,height:stage.offsetHeight};
    var bx=new Map(),boxes=[],jobs=[],sides=new Map(),used={},placed=[],pad=0;
    all.forEach(function(n){var o=box(n,R);bx.set(n,o);boxes.push(o);});
    var floor=Math.max.apply(null,boxes.map(function(o){return o.b;}))+20,top=Math.min.apply(null,boxes.map(function(o){return o.t;}))-2;
    map.forEach(function(v){
      var A=el(v.e.from),B=el(v.e.to);if(!A||!B||!bx.get(A)||!bx.get(B)){v.g.style.display='none';return;}
      var a=bx.get(A),b=bx.get(B),pl=plan(a,b,boxes,floor,top,R.width),j={v:v,a:a,b:b,pl:pl};jobs.push(j);
      [[a,pl.sa,b,'pa'],[b,pl.sb,a,'pb']].forEach(function(x){var key=boxes.indexOf(x[0])+x[1];if(!sides.has(key))sides.set(key,[]);sides.get(key).push({j:j,which:x[3],o:x[0],side:x[1],other:x[2]});});
    });
    /* several lines on one side of a box each get their own point, ordered by where they go, so no two start from the same spot */
    sides.forEach(function(list){var flat=list[0].side==='r'||list[0].side==='l',len=flat?list[0].o.h:list[0].o.w,step=Math.min(13,(len-14)/list.length);
      list.sort(function(p,q){return flat?p.other.cy-q.other.cy:p.other.cx-q.other.cx;}).forEach(function(x,i){x.j[x.which]=port(x.o,x.side,(i-(list.length-1)/2)*step);});});
    function lane(axis,val,dir){var key=axis+Math.round(val/7),n=used[key]||0;used[key]=n+1;return val+dir*Math.min(n,6)*7;}
    jobs.forEach(function(j){
      var v=j.v,P=j.pa,Q=j.pb,pl=j.pl,d,sx=Q[0]>=P[0]?1:-1;
      if(pl.k==='h'){var k=Math.max(24,Math.abs(Q[0]-P[0])/2);d='M'+P[0]+' '+P[1]+'C'+(P[0]+sx*k)+' '+P[1]+','+(Q[0]-sx*k)+' '+Q[1]+','+Q[0]+' '+Q[1];}
      else if(pl.k==='v'){var sy=Q[1]>=P[1]?1:-1,kk=Math.max(16,Math.abs(Q[1]-P[1])/2);d='M'+P[0]+' '+P[1]+'C'+P[0]+' '+(P[1]+sy*kk)+','+Q[0]+' '+(Q[1]-sy*kk)+','+Q[0]+' '+Q[1];}
      else if(pl.k==='z'){var mx=lane('x',pl.mx,pl.sa==='r'?1:-1),zp=[P,[mx,P[1]],[mx,Q[1]],Q];if(!free(zp,boxes,j.a,j.b))zp=[P,[pl.mx,P[1]],[pl.mx,Q[1]],Q];d=poly(zp);}
      else if(pl.k==='u'){var dirx=pl.sa==='r'?1:-1,x1=lane('x',pl.x1,dirx),x2=lane('x',pl.x2,-dirx),y=lane('y',pl.y,pl.y>=(j.a.cy+j.b.cy)/2?1:-1),up=[P,[x1,P[1]],[x1,y],[x2,y],[x2,Q[1]],Q];
        if(!free(up,boxes,j.a,j.b)){y=pl.y;up=[P,[pl.x1,P[1]],[pl.x1,y],[pl.x2,y],[pl.x2,Q[1]],Q];}pad=Math.max(pad,y+12-(R.height-stage._pad));d=poly(up);}
      else d='M'+j.a.cx+' '+j.a.cy+'L'+j.b.cx+' '+j.b.cy;
      v.g.style.display='';v.p.setAttribute('d',d);
      var L=v.p.getTotalLength(),e1=v.p.getPointAtLength(L),e0=v.p.getPointAtLength(Math.max(0,L-2));
      v.a.setAttribute('transform','translate('+e1.x+' '+e1.y+') rotate('+(Math.atan2(e1.y-e0.y,e1.x-e0.x)*180/Math.PI)+')');
      if(!v.t.textContent)return;
      var tw=v.t.getComputedTextLength()/2+4,best=null;
      /* along the line first; when every spot is taken, the same spots a row above or below */
      [0,-14,14,-28,28].some(function(dy){return [.5,.36,.64,.24,.76,.14,.86].some(function(at){var m=v.p.getPointAtLength(L*at),q={l:m.x-tw,r:m.x+tw,t:m.y-17+dy,b:m.y-2+dy,x:m.x,y:m.y-6+dy};
        if(!best)best=q;if(boxes.concat(placed).some(function(o){return hit(q,o);}))return false;best=q;return true;});});
      placed.push(best);v.t.setAttribute('x',best.x);v.t.setAttribute('y',best.y);
    });
    pad=Math.max(0,Math.round(pad));if(pad!==stage._pad){stage._pad=pad;stage.style.paddingBottom=pad+'px';}
  }
  if(window.ResizeObserver)new ResizeObserver(draw).observe(stage);
  window.addEventListener('load',draw);setTimeout(draw,0);
  return{svg:svg,map:map,draw:draw};
}
